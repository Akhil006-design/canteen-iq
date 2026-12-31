"""
Seeds a realistic, internally consistent 90-day Indian college canteen DEMO dataset.
"""
import random
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from app.models.entities import (
    Institution, User, UserRole, Category, MenuItem, Ingredient,
    RecipeIngredient, InventoryTransaction, InventoryTxType,
    Sale, SaleItem, PreparationRecord, WasteRecord
)
from app.core.security import get_password_hash


def seed_database(db: Session):
    if db.query(Institution).first():
        return

    rng = random.Random(42)

    # 1. Institution
    inst = Institution(
        name="National Institute Campus Canteen (DEMO)",
        code="NIC-DEMO",
        currency="INR",
        safety_buffer_pct=10.0,
        is_demo=True,
    )
    db.add(inst)
    db.flush()

    # 2. Users (one for each role)
    users = [
        User(institution_id=inst.id, full_name="Arjun Mehta", email="admin@canteeniq.demo",
             hashed_password=get_password_hash("Admin@123"), role=UserRole.admin),
        User(institution_id=inst.id, full_name="Priya Nair", email="kitchen@canteeniq.demo",
             hashed_password=get_password_hash("Kitchen@123"), role=UserRole.kitchen_manager),
        User(institution_id=inst.id, full_name="Dr. Rajesh Kulkarni", email="management@canteeniq.demo",
             hashed_password=get_password_hash("Manage@123"), role=UserRole.management),
        User(institution_id=inst.id, full_name="Ananya Sharma", email="student@canteeniq.demo",
             hashed_password=get_password_hash("Student@123"), role=UserRole.student),
    ]
    db.add_all(users)
    db.flush()

    # 3. Categories
    cats_data = [
        ("South Indian", "Classic breakfast & tiffin dishes", "Breakfast"),
        ("Main Meals", "Filling lunch and dinner plates", "Lunch"),
        ("Snacks & Quick Bites", "Fresh sandwiches and light snacks", "Snacks"),
        ("Beverages", "Hot chai, coffee and fresh juices", "All Day"),
    ]
    cats = {}
    for name, desc, period in cats_data:
        c = Category(name=name, description=desc, meal_period=period)
        db.add(c)
        db.flush()
        cats[name] = c

    # 4. Ingredients
    ing_data = [
        ("Rice (Sona Masoori)", "kg", 85.0, 25.0, 180.0, 58.0, "Cauvery Grains Co."),
        ("Urad Dal", "kg", 22.0, 10.0, 60.0, 128.0, "Deccan Pulses Ltd."),
        ("Wheat Flour (Atta)", "kg", 48.0, 15.0, 120.0, 44.0, "Shakti Mills"),
        ("Mixed Vegetables", "kg", 14.0, 15.0, 80.0, 52.0, "GreenHarvest Farms"),  # intentionally low stock
        ("Cooking Oil", "L", 30.0, 12.0, 80.0, 145.0, "SunPure Foods"),
        ("Milk (Toned)", "L", 18.0, 20.0, 100.0, 56.0, "Nandini Dairy"),  # intentionally low stock
        ("Tea Leaves", "kg", 4.5, 2.0, 15.0, 480.0, "Assam Estates"),
        ("Coffee Powder", "kg", 3.2, 2.0, 12.0, 640.0, "Coorg Roasters"),
        ("Bread Loaves", "pcs", 28.0, 15.0, 80.0, 42.0, "Campus Bakery"),
        ("Sugar", "kg", 24.0, 8.0, 60.0, 45.0, "SweetAgro"),
        ("Seasonal Fruits", "kg", 9.0, 10.0, 50.0, 110.0, "Orchard Fresh"),  # intentionally low stock
        ("Spices & Masala Mix", "kg", 6.5, 3.0, 20.0, 320.0, "Malabar Spices"),
    ]
    ings = {}
    for name, unit, stock, mn, mx, cost, sup in ing_data:
        ing = Ingredient(
            institution_id=inst.id, name=name, unit=unit, current_stock=stock,
            min_threshold=mn, max_threshold=mx, cost_per_unit=cost, supplier=sup
        )
        db.add(ing)
        db.flush()
        ings[name] = ing
        db.add(InventoryTransaction(
            ingredient_id=ing.id, tx_type=InventoryTxType.purchase,
            quantity=stock, unit_cost=cost, notes="Initial DEMO stock"
        ))

    # 5. Menu Items
    menu_data = [
        ("Idli (2 pcs)", "Steamed rice cakes served with sambar & coconut chutney", "South Indian", 30.0, 12.0, 10, 62),
        ("Masala Dosa", "Crispy fermented crepe stuffed with spiced potato filling", "South Indian", 55.0, 22.0, 12, 54),
        ("Ven Pongal", "Comforting rice and lentil dish tempered with ghee & pepper", "South Indian", 45.0, 18.0, 10, 38),
        ("Poori Bhaji", "Fluffy deep-fried whole wheat bread with potato curry", "South Indian", 50.0, 21.0, 15, 42),
        ("South Indian Meals", "Complete thali with rice, sambar, rasam, poriyal & curd", "Main Meals", 85.0, 38.0, 15, 78),
        ("Vegetable Rice", "Aromatic spiced rice cooked with fresh seasonal vegetables", "Main Meals", 65.0, 28.0, 15, 64),
        ("Veg Fried Rice", "Wok-tossed basmati rice with crunchy veggies & soy glaze", "Main Meals", 75.0, 32.0, 12, 50),
        ("Chapati Kurma", "Two soft whole-wheat chapatis with mixed vegetable kurma", "Main Meals", 55.0, 24.0, 12, 46),
        ("Veg Grill Sandwich", "Toasted sandwich with cucumber, tomato, potato & mint chutney", "Snacks & Quick Bites", 45.0, 19.0, 8, 52),
        ("Filter Tea", "Freshly brewed Assam tea with toned milk", "Beverages", 15.0, 5.0, 4, 120),
        ("South Filter Coffee", "Traditional decoction filter coffee with frothy milk", "Beverages", 20.0, 7.0, 4, 95),
        ("Fresh Fruit Juice", "Chilled seasonal fruit juice prepared to order", "Beverages", 40.0, 16.0, 5, 44),
    ]
    menu_items = []
    base_demands = {}
    for name, desc, cat_name, price, cost, ptime, b_dem in menu_data:
        it = MenuItem(
            institution_id=inst.id, category_id=cats[cat_name].id, name=name,
            description=desc, selling_price=price, cost_price=cost,
            is_available=True, is_vegetarian=True, prep_time_mins=ptime,
        )
        db.add(it)
        db.flush()
        menu_items.append(it)
        base_demands[it.id] = b_dem

    # Simple recipe links
    recipe_map = {
        "Idli (2 pcs)": [("Rice (Sona Masoori)", 0.08), ("Urad Dal", 0.03)],
        "Masala Dosa": [("Rice (Sona Masoori)", 0.09), ("Urad Dal", 0.03), ("Cooking Oil", 0.015)],
        "Ven Pongal": [("Rice (Sona Masoori)", 0.09), ("Urad Dal", 0.04)],
        "Poori Bhaji": [("Wheat Flour (Atta)", 0.12), ("Cooking Oil", 0.03)],
        "South Indian Meals": [("Rice (Sona Masoori)", 0.18), ("Mixed Vegetables", 0.12), ("Spices & Masala Mix", 0.01)],
        "Vegetable Rice": [("Rice (Sona Masoori)", 0.15), ("Mixed Vegetables", 0.10), ("Cooking Oil", 0.02)],
        "Veg Fried Rice": [("Rice (Sona Masoori)", 0.15), ("Mixed Vegetables", 0.09), ("Cooking Oil", 0.025)],
        "Chapati Kurma": [("Wheat Flour (Atta)", 0.12), ("Mixed Vegetables", 0.08)],
        "Veg Grill Sandwich": [("Bread Loaves", 0.12), ("Mixed Vegetables", 0.05)],
        "Filter Tea": [("Milk (Toned)", 0.10), ("Tea Leaves", 0.004), ("Sugar", 0.012)],
        "South Filter Coffee": [("Milk (Toned)", 0.12), ("Coffee Powder", 0.006), ("Sugar", 0.012)],
        "Fresh Fruit Juice": [("Seasonal Fruits", 0.18), ("Sugar", 0.015)],
    }
    for it in menu_items:
        for ing_name, qty in recipe_map.get(it.name, []):
            db.add(RecipeIngredient(
                menu_item_id=it.id, ingredient_id=ings[ing_name].id, quantity_per_serving=qty
            ))

    # 6. Generate 90 days of sales, preparation & waste records
    today = date.today()
    payment_methods = ["UPI", "UPI", "UPI", "Cash", "Campus Wallet", "Card"]
    tx_counter = 1000

    for days_ago in range(90, 0, -1):
        d = today - timedelta(days=days_ago)
        dow = d.weekday()  # 0=Mon .. 6=Sun
        if dow == 6:  # Sunday low campus traffic
            day_mult = 0.42
        elif dow == 5:  # Saturday moderate
            day_mult = 0.65
        elif dow in (0, 2, 4):  # Mon, Wed, Fri peak
            day_mult = 1.12
        else:
            day_mult = 1.0

        # Slight upward trend over 90 days
        trend = 1.0 + (90 - days_ago) * 0.001

        for it in menu_items:
            base = base_demands[it.id]
            noise = rng.uniform(0.84, 1.18)
            demand = max(4, int(round(base * day_mult * trend * noise)))
            # Prep slightly higher on average, sometimes under-prepped
            prep_factor = rng.uniform(0.96, 1.16)
            prepared = max(demand if rng.random() > 0.15 else demand - rng.randint(1, 5), int(round(demand * prep_factor)))
            sold = min(demand, prepared)
            leftover = max(0, prepared - sold)
            discarded = int(round(leftover * rng.uniform(0.35, 0.78))) if leftover > 0 else 0

            # Record preparation
            db.add(PreparationRecord(
                institution_id=inst.id, menu_item_id=it.id, prep_date=d,
                predicted_demand=demand, recommended_qty=int(round(demand * 1.10)),
                actual_prepared=prepared, actual_sold=sold, status="Completed",
            ))

            # Record waste if leftover > 0
            if leftover > 0:
                reason = "Overpreparation" if leftover > 5 else "End-of-day surplus"
                db.add(WasteRecord(
                    institution_id=inst.id, menu_item_id=it.id, waste_date=d,
                    prepared_qty=prepared, sold_qty=sold, leftover_qty=leftover,
                    discarded_qty=discarded, estimated_cost=round(discarded * it.cost_price, 2),
                    reason=reason,
                ))

            # Split daily sold into realistic transaction batches (3 to 6 transactions per item per day)
            # grouped by meal-period hours
            cat_name = next(k for k, v in cats.items() if v.id == it.category_id)
            remaining = sold
            n_tx = rng.randint(2, 4)
            for t_idx in range(n_tx):
                if remaining <= 0:
                    break
                q = remaining if t_idx == n_tx - 1 else max(1, remaining // (n_tx - t_idx))
                remaining -= q

                if cat_name == "South Indian":
                    hour = rng.choice([8, 8, 9, 9, 10])
                elif cat_name == "Main Meals":
                    hour = rng.choice([12, 12, 13, 13, 13, 14])
                elif cat_name == "Snacks & Quick Bites":
                    hour = rng.choice([11, 15, 16, 16, 17])
                else:
                    hour = rng.choice([8, 10, 11, 13, 15, 16, 17])

                sold_dt = datetime(d.year, d.month, d.day, hour, rng.randint(0, 59))
                line_total = round(q * it.selling_price, 2)
                tx_counter += 1
                sale = Sale(
                    institution_id=inst.id,
                    transaction_ref=f"CIQ-{d.strftime('%Y%m%d')}-{tx_counter}",
                    sold_at=sold_dt,
                    total_amount=line_total,
                    payment_method=rng.choice(payment_methods),
                    status="Completed",
                    is_demo=True,
                )
                db.add(sale)
                db.flush()
                db.add(SaleItem(
                    sale_id=sale.id, menu_item_id=it.id, quantity=q,
                    unit_price=it.selling_price, line_total=line_total
                ))

    db.commit()
