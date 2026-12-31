"""
Core API routes for CanteenIQ:
Dashboard, Forecasting, Menu, Inventory, Waste, Sales, Preparation, Analytics, What-If, Reports, Student.
"""
import csv
import io
from datetime import datetime, date, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.core.database import get_db
from app.api.deps import get_current_user, require_staff, require_admin
from app.models.entities import (
    User, Institution, Category, MenuItem, Ingredient, RecipeIngredient,
    InventoryTransaction, InventoryTxType, Sale, SaleItem,
    PreparationRecord, WasteRecord, DemandForecast
)
from app.schemas.schemas import (
    CategoryOut, MenuItemCreate, MenuItemUpdate, MenuItemOut, RecipeIngredientOut,
    IngredientCreate, IngredientAdjust, IngredientOut, InventoryTxOut,
    SaleCreate, WasteCreate, PrepCreate, WhatIfInput, SettingsUpdate
)
from app.ml.forecaster import train_and_evaluate, generate_forecasts, load_model_bundle

router = APIRouter(tags=["Core"])


def _ing_status(ing: Ingredient) -> str:
    if ing.current_stock <= 0:
        return "Out of Stock"
    if ing.current_stock < ing.min_threshold:
        return "Low Stock"
    if ing.current_stock > ing.max_threshold:
        return "Overstock"
    return "Healthy"


# ---------------------------------------------------------------------------
# Public Student Menu (no admin data exposed)
# ---------------------------------------------------------------------------
@router.get("/student/menu")
def get_student_menu(db: Session = Depends(get_db)):
    items = db.query(MenuItem).all()
    cats = {c.id: c.name for c in db.query(Category).all()}
    return [
        {
            "id": it.id,
            "name": it.name,
            "description": it.description,
            "category_name": cats.get(it.category_id, ""),
            "selling_price": it.selling_price,
            "is_available": it.is_available,
            "is_vegetarian": it.is_vegetarian,
            "prep_time_mins": it.prep_time_mins,
        }
        for it in items
    ]


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------
@router.get("/categories", response_model=List[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.id).all()


# ---------------------------------------------------------------------------
# Executive Dashboard Overview
# ---------------------------------------------------------------------------
@router.get("/dashboard/overview")
def get_dashboard_overview(
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    inst_id = current_user.institution_id
    inst = db.query(Institution).filter(Institution.id == inst_id).first()

    # Anchor end_date to latest available sale date so demo data always feels live
    max_sale_dt = db.query(func.max(Sale.sold_at)).filter(Sale.institution_id == inst_id).scalar()
    end_date = max_sale_dt.date() if max_sale_dt else date.today()
    start_date = end_date - timedelta(days=days - 1)
    prev_start = start_date - timedelta(days=days)
    prev_end = start_date - timedelta(days=1)

    sales_q = db.query(Sale).filter(
        Sale.institution_id == inst_id,
        func.date(Sale.sold_at) >= start_date,
        func.date(Sale.sold_at) <= end_date,
    )
    total_revenue = float(sales_q.with_entities(func.coalesce(func.sum(Sale.total_amount), 0.0)).scalar())
    total_orders = int(sales_q.count())
    avg_order_value = round(total_revenue / total_orders, 2) if total_orders > 0 else 0.0

    # Previous period for real comparison
    prev_rev = float(
        db.query(func.coalesce(func.sum(Sale.total_amount), 0.0))
        .filter(Sale.institution_id == inst_id, func.date(Sale.sold_at) >= prev_start, func.date(Sale.sold_at) <= prev_end)
        .scalar()
    )
    rev_change_pct = round(((total_revenue - prev_rev) / prev_rev) * 100.0, 1) if prev_rev > 0 else None

    # Today's (latest day) KPIs
    today_rev = float(
        db.query(func.coalesce(func.sum(Sale.total_amount), 0.0))
        .filter(Sale.institution_id == inst_id, func.date(Sale.sold_at) == end_date)
        .scalar()
    )
    today_orders = int(
        db.query(Sale).filter(Sale.institution_id == inst_id, func.date(Sale.sold_at) == end_date).count()
    )

    # Waste stats
    waste_rows = db.query(WasteRecord).filter(
        WasteRecord.institution_id == inst_id,
        WasteRecord.waste_date >= start_date,
        WasteRecord.waste_date <= end_date,
    ).all()
    total_prepared = sum(w.prepared_qty for w in waste_rows)
    total_discarded = sum(w.discarded_qty for w in waste_rows)
    total_waste_cost = round(sum(w.estimated_cost for w in waste_rows), 2)
    waste_pct = round((total_discarded / total_prepared) * 100.0, 2) if total_prepared > 0 else 0.0

    # Inventory health
    ingredients = db.query(Ingredient).filter(Ingredient.institution_id == inst_id).all()
    low_stock_items = [i for i in ingredients if i.current_stock < i.min_threshold]
    inv_health_pct = round(((len(ingredients) - len(low_stock_items)) / len(ingredients)) * 100.0, 1) if ingredients else 100.0

    # Next-day predicted demand
    next_day = end_date + timedelta(days=1)
    pred_demand_next = db.query(func.coalesce(func.sum(DemandForecast.predicted_demand), 0.0)).filter(
        DemandForecast.institution_id == inst_id,
        DemandForecast.forecast_date == next_day,
    ).scalar()

    # Revenue trend
    rev_trend_rows = (
        db.query(func.date(Sale.sold_at).label("d"), func.sum(Sale.total_amount).label("rev"), func.count(Sale.id).label("orders"))
        .filter(Sale.institution_id == inst_id, func.date(Sale.sold_at) >= start_date, func.date(Sale.sold_at) <= end_date)
        .group_by(func.date(Sale.sold_at))
        .order_by(func.date(Sale.sold_at))
        .all()
    )
    revenue_trend = [{"date": str(r.d), "revenue": round(float(r.rev), 2), "orders": int(r.orders)} for r in rev_trend_rows]

    # Top selling items
    top_items_rows = (
        db.query(MenuItem.name, func.sum(SaleItem.quantity).label("qty"), func.sum(SaleItem.line_total).label("rev"))
        .join(SaleItem, MenuItem.id == SaleItem.menu_item_id)
        .join(Sale, Sale.id == SaleItem.sale_id)
        .filter(Sale.institution_id == inst_id, func.date(Sale.sold_at) >= start_date, func.date(Sale.sold_at) <= end_date)
        .group_by(MenuItem.name)
        .order_by(desc("rev"))
        .limit(6)
        .all()
    )
    top_items = [{"name": r.name, "quantity": int(r.qty), "revenue": round(float(r.rev), 2)} for r in top_items_rows]

    # Revenue by category
    cat_rows = (
        db.query(Category.name, func.sum(SaleItem.line_total).label("rev"))
        .join(MenuItem, Category.id == MenuItem.category_id)
        .join(SaleItem, MenuItem.id == SaleItem.menu_item_id)
        .join(Sale, Sale.id == SaleItem.sale_id)
        .filter(Sale.institution_id == inst_id, func.date(Sale.sold_at) >= start_date, func.date(Sale.sold_at) <= end_date)
        .group_by(Category.name)
        .all()
    )
    category_revenue = [{"name": r.name, "value": round(float(r.rev), 2)} for r in cat_rows]

    # Peak hour distribution (dialect-aware for SQLite and PostgreSQL)
    is_sqlite = db.bind.dialect.name == "sqlite"
    hour_expr = func.strftime("%H", Sale.sold_at) if is_sqlite else func.extract("hour", Sale.sold_at)
    hour_rows = (
        db.query(hour_expr.label("hr"), func.sum(SaleItem.quantity).label("qty"))
        .join(SaleItem, Sale.id == SaleItem.sale_id)
        .filter(Sale.institution_id == inst_id, func.date(Sale.sold_at) >= start_date, func.date(Sale.sold_at) <= end_date)
        .group_by("hr")
        .order_by("hr")
        .all()
    )
    peak_hours = [{"hour": f"{int(r.hr):02d}:00", "orders": int(r.qty)} for r in hour_rows if r.hr is not None]

    # Waste trend
    waste_trend_rows = (
        db.query(WasteRecord.waste_date, func.sum(WasteRecord.discarded_qty).label("discarded"), func.sum(WasteRecord.estimated_cost).label("cost"))
        .filter(WasteRecord.institution_id == inst_id, WasteRecord.waste_date >= start_date, WasteRecord.waste_date <= end_date)
        .group_by(WasteRecord.waste_date)
        .order_by(WasteRecord.waste_date)
        .all()
    )
    waste_trend = [{"date": str(r.waste_date), "discarded": int(r.discarded), "cost": round(float(r.cost), 2)} for r in waste_trend_rows]

    # Data-driven insights & actionable recommendations
    insights = []
    if low_stock_items:
        names = ", ".join(i.name for i in low_stock_items[:3])
        insights.append({
            "type": "warning",
            "title": "Replenishment Required",
            "message": f"{len(low_stock_items)} ingredient(s) below minimum threshold: {names}.",
        })
    if top_items:
        insights.append({
            "type": "positive",
            "title": "Top Revenue Driver",
            "message": f"{top_items[0]['name']} generated ₹{top_items[0]['revenue']:,.0f} across {top_items[0]['quantity']} servings in the selected period.",
        })
    # Highest waste item
    hi_waste = (
        db.query(MenuItem.name, func.sum(WasteRecord.discarded_qty).label("disc"), func.sum(WasteRecord.estimated_cost).label("cost"))
        .join(MenuItem, WasteRecord.menu_item_id == MenuItem.id)
        .filter(WasteRecord.institution_id == inst_id, WasteRecord.waste_date >= start_date)
        .group_by(MenuItem.name)
        .order_by(desc("disc"))
        .first()
    )
    if hi_waste:
        insights.append({
            "type": "action",
            "title": "Waste Optimization Opportunity",
            "message": f"{hi_waste.name} had {int(hi_waste.disc)} discarded servings (est. ₹{float(hi_waste.cost):,.0f}). Review prep buffer.",
        })
    if peak_hours:
        busiest = max(peak_hours, key=lambda h: h["orders"])
        insights.append({
            "type": "info",
            "title": "Peak Service Hour",
            "message": f"Highest demand consistently occurs around {busiest['hour']} ({busiest['orders']} total servings in window).",
        })

    return {
        "is_demo": inst.is_demo if inst else True,
        "period_start": str(start_date),
        "period_end": str(end_date),
        "kpis": {
            "today_revenue": round(today_rev, 2),
            "today_orders": today_orders,
            "period_revenue": round(total_revenue, 2),
            "rev_change_pct": rev_change_pct,
            "total_orders": total_orders,
            "avg_order_value": avg_order_value,
            "predicted_demand_next_day": round(float(pred_demand_next or 0.0), 0),
            "waste_pct": waste_pct,
            "waste_cost": total_waste_cost,
            "inventory_health_pct": inv_health_pct,
            "low_stock_count": len(low_stock_items),
        },
        "charts": {
            "revenue_trend": revenue_trend,
            "top_items": top_items,
            "category_revenue": category_revenue,
            "peak_hours": peak_hours,
            "waste_trend": waste_trend,
        },
        "insights": insights,
    }


# ---------------------------------------------------------------------------
# Demand Forecasting (ML)
# ---------------------------------------------------------------------------
@router.get("/forecasts")
def get_forecasts(
    horizon: int = Query(7, ge=1, le=14),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    inst_id = current_user.institution_id
    bundle = load_model_bundle(inst_id)
    rows = (
        db.query(DemandForecast, MenuItem.name, Category.name)
        .join(MenuItem, DemandForecast.menu_item_id == MenuItem.id)
        .join(Category, MenuItem.category_id == Category.id)
        .filter(DemandForecast.institution_id == inst_id)
        .order_by(DemandForecast.forecast_date, MenuItem.name)
        .all()
    )
    if not rows:
        generated = generate_forecasts(db, inst_id, horizon_days=horizon)
        bundle = load_model_bundle(inst_id)
        forecast_list = generated
    else:
        forecast_list = [
            {
                "menu_item_id": fc.menu_item_id,
                "menu_item_name": item_name,
                "category_name": cat_name,
                "forecast_date": fc.forecast_date.isoformat(),
                "predicted_demand": fc.predicted_demand,
                "lower_bound": fc.lower_bound,
                "upper_bound": fc.upper_bound,
                "historical_avg": fc.historical_avg,
                "recommended_prep": fc.recommended_prep,
                "model_used": fc.model_used,
            }
            for fc, item_name, cat_name in rows
        ]

    # Actual vs predicted recent prep history (last 14 days)
    prep_hist = (
        db.query(
            PreparationRecord.prep_date,
            func.sum(PreparationRecord.predicted_demand).label("pred"),
            func.sum(PreparationRecord.actual_sold).label("actual"),
        )
        .filter(PreparationRecord.institution_id == inst_id)
        .group_by(PreparationRecord.prep_date)
        .order_by(desc(PreparationRecord.prep_date))
        .limit(14)
        .all()
    )
    actual_vs_pred = [
        {"date": str(r.prep_date), "predicted": int(r.pred), "actual": int(r.actual)}
        for r in reversed(prep_hist)
    ]

    return {
        "forecasts": forecast_list,
        "metrics": bundle["metrics"] if bundle else [],
        "best_model": bundle["best_model"] if bundle else "Weekday Average",
        "trained_at": bundle["trained_at"] if bundle else None,
        "train_days": bundle["train_days"] if bundle else 0,
        "test_days": bundle["test_days"] if bundle else 0,
        "actual_vs_predicted": actual_vs_pred,
    }


@router.post("/forecasts/train")
def retrain_forecast_model(
    horizon: int = Query(7, ge=1, le=14),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    eval_res = train_and_evaluate(db, current_user.institution_id)
    forecasts = generate_forecasts(db, current_user.institution_id, horizon_days=horizon)
    return {"evaluation": eval_res, "forecasts_generated": len(forecasts)}


# ---------------------------------------------------------------------------
# Menu Management CRUD
# ---------------------------------------------------------------------------
@router.get("/menu", response_model=List[MenuItemOut])
def list_menu_items(
    search: Optional[str] = None,
    category_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    q = db.query(MenuItem).filter(MenuItem.institution_id == current_user.institution_id)
    if search:
        q = q.filter(MenuItem.name.ilike(f"%{search}%"))
    if category_id:
        q = q.filter(MenuItem.category_id == category_id)
    items = q.order_by(MenuItem.name).all()
    cats = {c.id: c.name for c in db.query(Category).all()}

    # 30-day sales summary per item
    max_dt = db.query(func.max(Sale.sold_at)).filter(Sale.institution_id == current_user.institution_id).scalar()
    cutoff = (max_dt.date() - timedelta(days=30)) if max_dt else (date.today() - timedelta(days=30))
    sales_stats = (
        db.query(SaleItem.menu_item_id, func.sum(SaleItem.quantity), func.sum(SaleItem.line_total))
        .join(Sale, Sale.id == SaleItem.sale_id)
        .filter(Sale.institution_id == current_user.institution_id, func.date(Sale.sold_at) >= cutoff)
        .group_by(SaleItem.menu_item_id)
        .all()
    )
    stat_map = {mid: (int(qty), float(rev)) for mid, qty, rev in sales_stats}

    out = []
    for it in items:
        s_qty, s_rev = stat_map.get(it.id, (0, 0.0))
        recipes = [
            RecipeIngredientOut(
                id=ri.id,
                ingredient_id=ri.ingredient_id,
                ingredient_name=ri.ingredient.name,
                unit=ri.ingredient.unit,
                quantity_per_serving=ri.quantity_per_serving,
            )
            for ri in it.recipe_ingredients
        ]
        out.append(MenuItemOut(
            id=it.id, name=it.name, description=it.description, category_id=it.category_id,
            category_name=cats.get(it.category_id, ""), selling_price=it.selling_price,
            cost_price=it.cost_price, is_available=it.is_available, is_vegetarian=it.is_vegetarian,
            prep_time_mins=it.prep_time_mins, image_url=it.image_url, created_at=it.created_at,
            recipe_ingredients=recipes, total_sold_30d=s_qty, revenue_30d=round(s_rev, 2),
        ))
    return out


@router.post("/menu", response_model=MenuItemOut)
def create_menu_item(
    payload: MenuItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    data = payload.model_dump(exclude={"recipe_ingredients"})
    it = MenuItem(institution_id=current_user.institution_id, **data)
    db.add(it)
    db.flush()
    for ri in payload.recipe_ingredients:
        db.add(RecipeIngredient(
            menu_item_id=it.id, ingredient_id=ri.ingredient_id, quantity_per_serving=ri.quantity_per_serving
        ))
    db.commit()
    db.refresh(it)
    cat = db.query(Category).filter(Category.id == it.category_id).first()
    return MenuItemOut(
        id=it.id, name=it.name, description=it.description, category_id=it.category_id,
        category_name=cat.name if cat else "", selling_price=it.selling_price,
        cost_price=it.cost_price, is_available=it.is_available, is_vegetarian=it.is_vegetarian,
        prep_time_mins=it.prep_time_mins, image_url=it.image_url, created_at=it.created_at,
    )


@router.put("/menu/{item_id}", response_model=MenuItemOut)
def update_menu_item(
    item_id: int,
    payload: MenuItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    it = db.query(MenuItem).filter(MenuItem.id == item_id, MenuItem.institution_id == current_user.institution_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Menu item not found")
    for k, v in payload.model_dump(exclude_unset=True, exclude={"recipe_ingredients"}).items():
        setattr(it, k, v)
    if payload.recipe_ingredients is not None:
        db.query(RecipeIngredient).filter(RecipeIngredient.menu_item_id == it.id).delete()
        for ri in payload.recipe_ingredients:
            db.add(RecipeIngredient(
                menu_item_id=it.id, ingredient_id=ri.ingredient_id, quantity_per_serving=ri.quantity_per_serving
            ))
    db.commit()
    db.refresh(it)
    cat = db.query(Category).filter(Category.id == it.category_id).first()
    return MenuItemOut(
        id=it.id, name=it.name, description=it.description, category_id=it.category_id,
        category_name=cat.name if cat else "", selling_price=it.selling_price,
        cost_price=it.cost_price, is_available=it.is_available, is_vegetarian=it.is_vegetarian,
        prep_time_mins=it.prep_time_mins, image_url=it.image_url, created_at=it.created_at,
    )


@router.delete("/menu/{item_id}")
def delete_menu_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    it = db.query(MenuItem).filter(MenuItem.id == item_id, MenuItem.institution_id == current_user.institution_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Menu item not found")
    db.delete(it)
    db.commit()
    return {"message": "Menu item deleted"}


# ---------------------------------------------------------------------------
# Inventory Management
# ---------------------------------------------------------------------------
@router.get("/inventory", response_model=List[IngredientOut])
def list_inventory(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    ings = db.query(Ingredient).filter(Ingredient.institution_id == current_user.institution_id).order_by(Ingredient.name).all()
    return [
        IngredientOut(
            id=i.id, name=i.name, unit=i.unit, current_stock=round(i.current_stock, 2),
            min_threshold=i.min_threshold, max_threshold=i.max_threshold,
            cost_per_unit=i.cost_per_unit, supplier=i.supplier,
            status=_ing_status(i), last_updated=i.last_updated,
        )
        for i in ings
    ]


@router.post("/inventory", response_model=IngredientOut)
def create_ingredient(
    payload: IngredientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    ing = Ingredient(institution_id=current_user.institution_id, **payload.model_dump())
    db.add(ing)
    db.flush()
    if payload.current_stock > 0:
        db.add(InventoryTransaction(
            ingredient_id=ing.id, tx_type=InventoryTxType.purchase,
            quantity=payload.current_stock, unit_cost=payload.cost_per_unit, notes="Initial stock"
        ))
    db.commit()
    db.refresh(ing)
    return IngredientOut(
        id=ing.id, name=ing.name, unit=ing.unit, current_stock=ing.current_stock,
        min_threshold=ing.min_threshold, max_threshold=ing.max_threshold,
        cost_per_unit=ing.cost_per_unit, supplier=ing.supplier,
        status=_ing_status(ing), last_updated=ing.last_updated,
    )


@router.post("/inventory/{ing_id}/adjust", response_model=IngredientOut)
def adjust_inventory(
    ing_id: int,
    payload: IngredientAdjust,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    ing = db.query(Ingredient).filter(Ingredient.id == ing_id, Ingredient.institution_id == current_user.institution_id).first()
    if not ing:
        raise HTTPException(status_code=404, detail="Ingredient not found")
    try:
        tx_type = InventoryTxType(payload.tx_type)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid transaction type")

    if tx_type == InventoryTxType.purchase:
        ing.current_stock += payload.quantity
    elif tx_type in (InventoryTxType.consumption, InventoryTxType.waste):
        ing.current_stock = max(0.0, ing.current_stock - payload.quantity)
    else:
        ing.current_stock = payload.quantity

    db.add(InventoryTransaction(
        ingredient_id=ing.id, tx_type=tx_type, quantity=payload.quantity,
        unit_cost=payload.unit_cost if payload.unit_cost is not None else ing.cost_per_unit,
        notes=payload.notes,
    ))
    db.commit()
    db.refresh(ing)
    return IngredientOut(
        id=ing.id, name=ing.name, unit=ing.unit, current_stock=round(ing.current_stock, 2),
        min_threshold=ing.min_threshold, max_threshold=ing.max_threshold,
        cost_per_unit=ing.cost_per_unit, supplier=ing.supplier,
        status=_ing_status(ing), last_updated=ing.last_updated,
    )


@router.get("/inventory/transactions", response_model=List[InventoryTxOut])
def list_inventory_transactions(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    rows = (
        db.query(InventoryTransaction, Ingredient.name)
        .join(Ingredient, InventoryTransaction.ingredient_id == Ingredient.id)
        .filter(Ingredient.institution_id == current_user.institution_id)
        .order_by(desc(InventoryTransaction.created_at))
        .limit(50)
        .all()
    )
    return [
        InventoryTxOut(
            id=tx.id, ingredient_id=tx.ingredient_id, ingredient_name=iname,
            tx_type=tx.tx_type.value, quantity=tx.quantity, unit_cost=tx.unit_cost,
            notes=tx.notes, created_at=tx.created_at,
        )
        for tx, iname in rows
    ]


# ---------------------------------------------------------------------------
# Smart Preparation Planning
# ---------------------------------------------------------------------------
@router.post("/preparations")
def record_preparation(
    payload: PrepCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    it = db.query(MenuItem).filter(MenuItem.id == payload.menu_item_id, MenuItem.institution_id == current_user.institution_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Menu item not found")

    fc = db.query(DemandForecast).filter(
        DemandForecast.institution_id == current_user.institution_id,
        DemandForecast.menu_item_id == it.id,
        DemandForecast.forecast_date == payload.prep_date,
    ).first()

    rec = PreparationRecord(
        institution_id=current_user.institution_id,
        menu_item_id=it.id,
        prep_date=payload.prep_date,
        predicted_demand=int(round(fc.predicted_demand)) if fc else 0,
        recommended_qty=fc.recommended_prep if fc else payload.actual_prepared,
        actual_prepared=payload.actual_prepared,
        notes=payload.notes,
        status=payload.status,
    )
    db.add(rec)

    # Deduct recipe ingredients transparently
    for ri in it.recipe_ingredients:
        consumed = round(ri.quantity_per_serving * payload.actual_prepared, 3)
        ri.ingredient.current_stock = max(0.0, ri.ingredient.current_stock - consumed)
        db.add(InventoryTransaction(
            ingredient_id=ri.ingredient_id,
            tx_type=InventoryTxType.consumption,
            quantity=consumed,
            unit_cost=ri.ingredient.cost_per_unit,
            notes=f"Auto-consumed for {payload.actual_prepared}x {it.name}",
        ))

    db.commit()
    return {"message": "Preparation recorded and ingredients deducted", "id": rec.id}


# ---------------------------------------------------------------------------
# Food Waste Analytics
# ---------------------------------------------------------------------------
@router.get("/waste")
def get_waste_analytics(
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    inst_id = current_user.institution_id
    max_dt = db.query(func.max(WasteRecord.waste_date)).filter(WasteRecord.institution_id == inst_id).scalar()
    end_date = max_dt if max_dt else date.today()
    start_date = end_date - timedelta(days=days - 1)

    rows = (
        db.query(WasteRecord, MenuItem.name, Category.name)
        .join(MenuItem, WasteRecord.menu_item_id == MenuItem.id)
        .join(Category, MenuItem.category_id == Category.id)
        .filter(WasteRecord.institution_id == inst_id, WasteRecord.waste_date >= start_date, WasteRecord.waste_date <= end_date)
        .order_by(desc(WasteRecord.waste_date))
        .all()
    )
    total_prep = sum(r[0].prepared_qty for r in rows)
    total_leftover = sum(r[0].leftover_qty for r in rows)
    total_discarded = sum(r[0].discarded_qty for r in rows)
    total_cost = round(sum(r[0].estimated_cost for r in rows), 2)
    waste_pct = round((total_discarded / total_prep) * 100.0, 2) if total_prep > 0 else 0.0

    by_item = {}
    by_date = {}
    records = []
    for w, iname, cname in rows:
        by_item.setdefault(iname, {"name": iname, "discarded": 0, "leftover": 0, "cost": 0.0})
        by_item[iname]["discarded"] += w.discarded_qty
        by_item[iname]["leftover"] += w.leftover_qty
        by_item[iname]["cost"] = round(by_item[iname]["cost"] + w.estimated_cost, 2)

        ds = w.waste_date.isoformat()
        by_date.setdefault(ds, {"date": ds, "discarded": 0, "leftover": 0, "cost": 0.0})
        by_date[ds]["discarded"] += w.discarded_qty
        by_date[ds]["leftover"] += w.leftover_qty
        by_date[ds]["cost"] = round(by_date[ds]["cost"] + w.estimated_cost, 2)

        if len(records) < 40:
            records.append({
                "id": w.id, "menu_item_id": w.menu_item_id, "menu_item_name": iname,
                "category_name": cname, "waste_date": ds, "prepared_qty": w.prepared_qty,
                "sold_qty": w.sold_qty, "leftover_qty": w.leftover_qty,
                "discarded_qty": w.discarded_qty,
                "waste_pct": round((w.discarded_qty / w.prepared_qty) * 100.0, 1) if w.prepared_qty > 0 else 0.0,
                "estimated_cost": w.estimated_cost, "reason": w.reason,
            })

    return {
        "summary": {
            "total_prepared": total_prep,
            "total_leftover": total_leftover,
            "total_discarded": total_discarded,
            "waste_pct": waste_pct,
            "total_cost": total_cost,
        },
        "by_item": sorted(by_item.values(), key=lambda x: x["discarded"], reverse=True),
        "trend": sorted(by_date.values(), key=lambda x: x["date"]),
        "records": records,
    }


@router.post("/waste")
def create_waste_record(
    payload: WasteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    it = db.query(MenuItem).filter(MenuItem.id == payload.menu_item_id, MenuItem.institution_id == current_user.institution_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Menu item not found")
    est_cost = round(payload.discarded_qty * it.cost_price, 2)
    w = WasteRecord(
        institution_id=current_user.institution_id,
        menu_item_id=it.id,
        waste_date=payload.waste_date,
        prepared_qty=payload.prepared_qty,
        sold_qty=payload.sold_qty,
        leftover_qty=payload.leftover_qty,
        discarded_qty=payload.discarded_qty,
        estimated_cost=est_cost,
        reason=payload.reason,
    )
    db.add(w)
    db.commit()
    return {"message": "Waste record logged", "id": w.id, "estimated_cost": est_cost}


# ---------------------------------------------------------------------------
# Sales & Revenue
# ---------------------------------------------------------------------------
@router.get("/sales")
def list_sales(
    days: int = Query(30, ge=1, le=90),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    inst_id = current_user.institution_id
    max_dt = db.query(func.max(Sale.sold_at)).filter(Sale.institution_id == inst_id).scalar()
    end_date = max_dt.date() if max_dt else date.today()
    start_date = end_date - timedelta(days=days - 1)

    sales_q = db.query(Sale).filter(
        Sale.institution_id == inst_id,
        func.date(Sale.sold_at) >= start_date,
        func.date(Sale.sold_at) <= end_date,
    )
    total_rev = float(sales_q.with_entities(func.coalesce(func.sum(Sale.total_amount), 0.0)).scalar())
    total_orders = int(sales_q.count())
    aov = round(total_rev / total_orders, 2) if total_orders > 0 else 0.0

    # Payment breakdown
    pm_rows = sales_q.with_entities(Sale.payment_method, func.sum(Sale.total_amount), func.count(Sale.id)).group_by(Sale.payment_method).all()
    payments = [{"method": r[0], "revenue": round(float(r[1]), 2), "orders": int(r[2])} for r in pm_rows]

    recent = sales_q.order_by(desc(Sale.sold_at)).limit(limit).all()
    items_out = []
    for s in recent:
        items_out.append({
            "id": s.id,
            "transaction_ref": s.transaction_ref,
            "sold_at": s.sold_at.isoformat(),
            "total_amount": s.total_amount,
            "payment_method": s.payment_method,
            "status": s.status,
            "items": [
                {
                    "menu_item_id": si.menu_item_id,
                    "menu_item_name": si.menu_item.name if si.menu_item else "",
                    "quantity": si.quantity,
                    "unit_price": si.unit_price,
                    "line_total": si.line_total,
                }
                for si in s.items
            ],
        })

    return {
        "summary": {"total_revenue": round(total_rev, 2), "total_orders": total_orders, "avg_order_value": aov},
        "payments": payments,
        "transactions": items_out,
    }


@router.post("/sales")
def create_sale(
    payload: SaleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    if not payload.items:
        raise HTTPException(status_code=400, detail="Sale must contain at least one item")
    sold_dt = payload.sold_at or datetime.utcnow()
    total = 0.0
    sale_items = []
    for line in payload.items:
        it = db.query(MenuItem).filter(MenuItem.id == line.menu_item_id, MenuItem.institution_id == current_user.institution_id).first()
        if not it:
            raise HTTPException(status_code=404, detail=f"Menu item {line.menu_item_id} not found")
        lt = round(it.selling_price * line.quantity, 2)
        total += lt
        sale_items.append(SaleItem(menu_item_id=it.id, quantity=line.quantity, unit_price=it.selling_price, line_total=lt))

    ref = f"CIQ-{sold_dt.strftime('%Y%m%d%H%M%S')}"
    sale = Sale(
        institution_id=current_user.institution_id,
        transaction_ref=ref,
        sold_at=sold_dt,
        total_amount=round(total, 2),
        payment_method=payload.payment_method,
        status="Completed",
        is_demo=False,
    )
    db.add(sale)
    db.flush()
    for si in sale_items:
        si.sale_id = sale.id
        db.add(si)
    db.commit()
    return {"message": "Sale recorded", "transaction_ref": ref, "total_amount": round(total, 2)}


# ---------------------------------------------------------------------------
# What-If Simulator (pure hypothetical computation, never modifies DB)
# ---------------------------------------------------------------------------
@router.post("/simulator/what-if")
def run_what_if(
    payload: WhatIfInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    inst_id = current_user.institution_id
    items_q = db.query(MenuItem).filter(MenuItem.institution_id == inst_id)
    if payload.menu_item_id:
        items_q = items_q.filter(MenuItem.id == payload.menu_item_id)
    items = items_q.all()

    base_rev = 0.0
    base_cost = 0.0
    base_waste_cost = 0.0
    sim_rev = 0.0
    sim_cost = 0.0
    sim_waste_cost = 0.0

    max_dt = db.query(func.max(PreparationRecord.prep_date)).filter(PreparationRecord.institution_id == inst_id).scalar()
    cutoff = (max_dt - timedelta(days=30)) if max_dt else (date.today() - timedelta(days=30))

    for it in items:
        avg_dem = db.query(func.coalesce(func.avg(PreparationRecord.actual_sold), 40)).filter(
            PreparationRecord.institution_id == inst_id,
            PreparationRecord.menu_item_id == it.id,
            PreparationRecord.prep_date >= cutoff,
        ).scalar()
        avg_dem = float(avg_dem or 40.0)
        base_prep = avg_dem * 1.10
        base_sold = min(avg_dem, base_prep)
        base_left = max(0.0, base_prep - base_sold)

        base_rev += base_sold * it.selling_price
        base_cost += base_prep * it.cost_price
        base_waste_cost += base_left * 0.55 * it.cost_price

        # Scenario
        s_dem = avg_dem * (1.0 + payload.demand_change_pct / 100.0)
        s_prep = s_dem * (1.0 + payload.safety_buffer_pct / 100.0) * (1.0 + payload.prep_change_pct / 100.0)
        s_price = it.selling_price * (1.0 + payload.price_change_pct / 100.0)
        s_unit_cost = it.cost_price * (1.0 + payload.ingredient_cost_change_pct / 100.0)
        s_sold = min(s_dem, s_prep)
        s_left = max(0.0, s_prep - s_sold)

        sim_rev += s_sold * s_price
        sim_cost += s_prep * s_unit_cost
        sim_waste_cost += s_left * 0.55 * s_unit_cost

    base_profit = base_rev - base_cost
    sim_profit = sim_rev - sim_cost

    return {
        "disclaimer": "Hypothetical daily scenario based on 30-day average demand. No live database records were modified.",
        "baseline": {
            "revenue": round(base_rev, 2),
            "prep_cost": round(base_cost, 2),
            "waste_cost": round(base_waste_cost, 2),
            "profit": round(base_profit, 2),
        },
        "simulated": {
            "revenue": round(sim_rev, 2),
            "prep_cost": round(sim_cost, 2),
            "waste_cost": round(sim_waste_cost, 2),
            "profit": round(sim_profit, 2),
        },
        "delta": {
            "revenue": round(sim_rev - base_rev, 2),
            "prep_cost": round(sim_cost - base_cost, 2),
            "waste_cost": round(sim_waste_cost - base_waste_cost, 2),
            "profit": round(sim_profit - base_profit, 2),
        },
    }


# ---------------------------------------------------------------------------
# Reports (CSV & PDF)
# ---------------------------------------------------------------------------
@router.get("/reports/csv")
def export_report_csv(
    report_type: str = Query("sales", pattern="^(sales|waste|inventory|forecast)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    inst_id = current_user.institution_id
    buf = io.StringIO()
    writer = csv.writer(buf)

    if report_type == "inventory":
        writer.writerow(["Ingredient", "Unit", "Current Stock", "Min Threshold", "Cost per Unit (INR)", "Supplier", "Status"])
        for i in db.query(Ingredient).filter(Ingredient.institution_id == inst_id).order_by(Ingredient.name).all():
            writer.writerow([i.name, i.unit, i.current_stock, i.min_threshold, i.cost_per_unit, i.supplier, _ing_status(i)])
    elif report_type == "waste":
        writer.writerow(["Date", "Menu Item", "Prepared", "Sold", "Leftover", "Discarded", "Estimated Cost (INR)", "Reason"])
        for w, iname in (
            db.query(WasteRecord, MenuItem.name).join(MenuItem, WasteRecord.menu_item_id == MenuItem.id)
            .filter(WasteRecord.institution_id == inst_id).order_by(desc(WasteRecord.waste_date)).limit(500).all()
        ):
            writer.writerow([w.waste_date, iname, w.prepared_qty, w.sold_qty, w.leftover_qty, w.discarded_qty, w.estimated_cost, w.reason])
    elif report_type == "forecast":
        writer.writerow(["Forecast Date", "Menu Item", "Predicted Demand", "Recommended Prep", "Historical Avg", "Model"])
        for fc, iname in (
            db.query(DemandForecast, MenuItem.name).join(MenuItem, DemandForecast.menu_item_id == MenuItem.id)
            .filter(DemandForecast.institution_id == inst_id).order_by(DemandForecast.forecast_date, MenuItem.name).all()
        ):
            writer.writerow([fc.forecast_date, iname, fc.predicted_demand, fc.recommended_prep, fc.historical_avg, fc.model_used])
    else:
        writer.writerow(["Transaction Ref", "Date", "Amount (INR)", "Payment Method", "Status"])
        for s in db.query(Sale).filter(Sale.institution_id == inst_id).order_by(desc(Sale.sold_at)).limit(500).all():
            writer.writerow([s.transaction_ref, s.sold_at.isoformat(), s.total_amount, s.payment_method, s.status])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=canteeniq_{report_type}_report.csv"},
    )


@router.get("/reports/pdf")
def export_report_pdf(
    report_type: str = Query("operational"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors

    inst_id = current_user.institution_id
    inst = db.query(Institution).filter(Institution.id == inst_id).first()
    total_rev = float(db.query(func.coalesce(func.sum(Sale.total_amount), 0.0)).filter(Sale.institution_id == inst_id).scalar())
    total_orders = int(db.query(Sale).filter(Sale.institution_id == inst_id).count())
    total_waste_cost = float(db.query(func.coalesce(func.sum(WasteRecord.estimated_cost), 0.0)).filter(WasteRecord.institution_id == inst_id).scalar())
    low_stock = db.query(Ingredient).filter(Ingredient.institution_id == inst_id, Ingredient.current_stock < Ingredient.min_threshold).all()

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Header bar
    c.setFillColor(colors.HexColor("#173C32"))
    c.rect(0, height - 80, width, 80, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(40, height - 45, "CanteenIQ — Operational Intelligence Report")
    c.setFont("Helvetica", 10)
    c.drawString(40, height - 64, f"Institution: {inst.name if inst else 'Demo Canteen'} | Report: {report_type.title()} | Generated: {date.today().isoformat()}")

    y = height - 120
    c.setFillColor(colors.HexColor("#252C29"))
    c.setFont("Helvetica-Bold", 13)
    c.drawString(40, y, "Executive Summary (All Recorded Data)")
    y -= 24
    c.setFont("Helvetica", 11)
    c.drawString(40, y, f"Total Revenue: INR {total_rev:,.2f}")
    y -= 18
    c.drawString(40, y, f"Total Orders: {total_orders:,}")
    y -= 18
    c.drawString(40, y, f"Estimated Food Waste Cost: INR {total_waste_cost:,.2f}")
    y -= 18
    c.drawString(40, y, f"Low-Stock Ingredients Requiring Replenishment: {len(low_stock)}")
    y -= 32

    if low_stock:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, y, "Low-Stock Alerts")
        y -= 20
        c.setFont("Helvetica", 10)
        for ing in low_stock[:10]:
            c.drawString(50, y, f"- {ing.name}: {ing.current_stock} {ing.unit} (min {ing.min_threshold} {ing.unit})")
            y -= 16

    c.setFont("Helvetica-Oblique", 9)
    c.setFillColor(colors.HexColor("#77817A"))
    c.drawString(40, 40, "Generated by CanteenIQ. Predict Demand. Reduce Waste. Serve Smarter.")
    c.save()
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=canteeniq_{report_type}_report.pdf"},
    )


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
@router.get("/settings")
def get_settings(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    inst = db.query(Institution).filter(Institution.id == current_user.institution_id).first()
    return {
        "institution_name": inst.name if inst else "",
        "code": inst.code if inst else "",
        "currency": inst.currency if inst else "INR",
        "safety_buffer_pct": inst.safety_buffer_pct if inst else 10.0,
        "is_demo": inst.is_demo if inst else True,
    }


@router.put("/settings")
def update_settings(
    payload: SettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    inst = db.query(Institution).filter(Institution.id == current_user.institution_id).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Institution not found")
    if payload.institution_name is not None:
        inst.name = payload.institution_name
    if payload.safety_buffer_pct is not None:
        inst.safety_buffer_pct = payload.safety_buffer_pct
    db.commit()
    return {"message": "Settings updated"}
