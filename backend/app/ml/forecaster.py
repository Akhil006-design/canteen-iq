"""
Real ML Demand Forecasting Engine for CanteenIQ.
Compares:
  1. Moving Average Baseline (7-day)
  2. Weekday Historical Average
  3. Random Forest Regressor
  4. Gradient Boosting Regressor
Evaluates on a held-out chronological test split (last 14 days) using MAE, RMSE, and safe MAPE.
Never reports training accuracy as forecasting accuracy.
"""
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import numpy as np
import pandas as pd
import joblib
from sqlalchemy.orm import Session
from sqlalchemy import func
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

from app.models.entities import Sale, SaleItem, MenuItem, Category, DemandForecast, Institution

MODEL_DIR = Path(__file__).resolve().parent.parent.parent.parent / "ml" / "saved_models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> Optional[float]:
    mask = y_true > 0
    if not np.any(mask):
        return None
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0)


def load_daily_demand_df(db: Session, institution_id: int) -> pd.DataFrame:
    rows = (
        db.query(
            func.date(Sale.sold_at).label("sale_date"),
            SaleItem.menu_item_id.label("menu_item_id"),
            func.sum(SaleItem.quantity).label("qty"),
        )
        .join(SaleItem, Sale.id == SaleItem.sale_id)
        .filter(Sale.institution_id == institution_id)
        .group_by(func.date(Sale.sold_at), SaleItem.menu_item_id)
        .all()
    )
    if not rows:
        return pd.DataFrame(columns=["sale_date", "menu_item_id", "qty"])

    df = pd.DataFrame(
        [{"sale_date": pd.to_datetime(r.sale_date), "menu_item_id": r.menu_item_id, "qty": float(r.qty)} for r in rows]
    )
    min_d, max_d = df["sale_date"].min(), df["sale_date"].max()
    all_dates = pd.date_range(min_d, max_d, freq="D")
    all_items = df["menu_item_id"].unique()
    idx = pd.MultiIndex.from_product([all_dates, all_items], names=["sale_date", "menu_item_id"])
    df = df.set_index(["sale_date", "menu_item_id"]).reindex(idx, fill_value=0.0).reset_index()

    # Attach item metadata
    items = db.query(MenuItem).filter(MenuItem.institution_id == institution_id).all()
    price_map = {it.id: it.selling_price for it in items}
    cat_map = {it.id: it.category_id for it in items}
    df["price"] = df["menu_item_id"].map(price_map).fillna(0.0)
    df["category_id"] = df["menu_item_id"].map(cat_map).fillna(0)
    return df.sort_values(["menu_item_id", "sale_date"]).reset_index(drop=True)


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["menu_item_id", "sale_date"]).copy()
    df["day_of_week"] = df["sale_date"].dt.dayofweek
    df["month"] = df["sale_date"].dt.month
    df["day_of_month"] = df["sale_date"].dt.day
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    grp = df.groupby("menu_item_id")["qty"]
    df["lag_1"] = grp.shift(1)
    df["lag_7"] = grp.shift(7)
    df["rolling_7"] = grp.transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
    df["rolling_14"] = grp.transform(lambda s: s.shift(1).rolling(14, min_periods=1).mean())
    df["weekday_avg"] = (
        df.groupby(["menu_item_id", "day_of_week"])["qty"]
        .transform(lambda s: s.shift(1).expanding().mean())
    )
    df = df.fillna({"lag_1": 0.0, "lag_7": 0.0, "rolling_7": 0.0, "rolling_14": 0.0, "weekday_avg": 0.0})
    return df


FEATURE_COLS = [
    "menu_item_id", "category_id", "price", "day_of_week",
    "month", "day_of_month", "is_weekend",
    "lag_1", "lag_7", "rolling_7", "rolling_14", "weekday_avg",
]


def train_and_evaluate(db: Session, institution_id: int) -> Dict[str, Any]:
    raw_df = load_daily_demand_df(db, institution_id)
    if raw_df.empty or raw_df["sale_date"].nunique() < 21:
        return {
            "status": "insufficient_data",
            "message": "At least 21 days of historical sales data are required for ML evaluation. Using baseline averages.",
            "models": [],
            "best_model": "Moving Average (7d)",
        }

    feat_df = add_features(raw_df)
    cutoff = feat_df["sale_date"].max() - pd.Timedelta(days=14)
    train = feat_df[feat_df["sale_date"] <= cutoff].copy()
    test = feat_df[feat_df["sale_date"] > cutoff].copy()

    # Drop first 7 days of train where lag_7 isn't warm
    train = train[train["sale_date"] >= feat_df["sale_date"].min() + pd.Timedelta(days=7)]

    y_test = test["qty"].values
    results = []

    # 1. Moving Average Baseline
    ma_pred = np.maximum(0, test["rolling_7"].values)
    results.append({
        "model": "Moving Average (7d)",
        "mae": round(float(mean_absolute_error(y_test, ma_pred)), 2),
        "rmse": round(float(root_mean_squared_error(y_test, ma_pred)), 2),
        "mape": round(safe_mape(y_test, ma_pred), 2) if safe_mape(y_test, ma_pred) is not None else None,
        "type": "baseline",
    })

    # 2. Weekday Historical Average
    wd_pred = np.maximum(0, test["weekday_avg"].values)
    results.append({
        "model": "Weekday Average",
        "mae": round(float(mean_absolute_error(y_test, wd_pred)), 2),
        "rmse": round(float(root_mean_squared_error(y_test, wd_pred)), 2),
        "mape": round(safe_mape(y_test, wd_pred), 2) if safe_mape(y_test, wd_pred) is not None else None,
        "type": "baseline",
    })

    # 3. Random Forest
    rf = RandomForestRegressor(n_estimators=120, max_depth=10, random_state=42, n_jobs=-1)
    rf.fit(train[FEATURE_COLS], train["qty"])
    rf_pred = np.maximum(0, rf.predict(test[FEATURE_COLS]))
    results.append({
        "model": "Random Forest Regressor",
        "mae": round(float(mean_absolute_error(y_test, rf_pred)), 2),
        "rmse": round(float(root_mean_squared_error(y_test, rf_pred)), 2),
        "mape": round(safe_mape(y_test, rf_pred), 2) if safe_mape(y_test, rf_pred) is not None else None,
        "type": "ml",
    })

    # 4. Gradient Boosting
    gb = GradientBoostingRegressor(n_estimators=120, max_depth=4, learning_rate=0.08, random_state=42)
    gb.fit(train[FEATURE_COLS], train["qty"])
    gb_pred = np.maximum(0, gb.predict(test[FEATURE_COLS]))
    results.append({
        "model": "Gradient Boosting Regressor",
        "mae": round(float(mean_absolute_error(y_test, gb_pred)), 2),
        "rmse": round(float(root_mean_squared_error(y_test, gb_pred)), 2),
        "mape": round(safe_mape(y_test, gb_pred), 2) if safe_mape(y_test, gb_pred) is not None else None,
        "type": "ml",
    })

    best = min(results, key=lambda r: r["mae"])
    best_name = best["model"]

    # Retrain best ML model on full history for forward forecasting
    full_train = feat_df[feat_df["sale_date"] >= feat_df["sale_date"].min() + pd.Timedelta(days=7)]
    chosen_estimator = rf if best_name == "Random Forest Regressor" else gb
    chosen_estimator.fit(full_train[FEATURE_COLS], full_train["qty"])

    model_path = MODEL_DIR / f"demand_model_inst_{institution_id}.joblib"
    joblib.dump({
        "model": chosen_estimator,
        "model_name": best_name if best["type"] == "ml" else "Random Forest Regressor",
        "metrics": results,
        "best_model": best_name,
        "residual_std": float(np.std(y_test - (rf_pred if best_name == "Random Forest Regressor" else gb_pred))),
        "train_days": int(raw_df["sale_date"].nunique()),
        "test_days": int(test["sale_date"].nunique()),
        "trained_at": date.today().isoformat(),
    }, model_path)

    return {
        "status": "trained",
        "models": results,
        "best_model": best_name,
        "train_days": int(raw_df["sale_date"].nunique()),
        "test_days": int(test["sale_date"].nunique()),
    }


def load_model_bundle(institution_id: int) -> Optional[Dict[str, Any]]:
    model_path = MODEL_DIR / f"demand_model_inst_{institution_id}.joblib"
    if not model_path.exists():
        return None
    try:
        return joblib.load(model_path)
    except Exception:
        return None


def generate_forecasts(db: Session, institution_id: int, horizon_days: int = 7) -> List[Dict[str, Any]]:
    inst = db.query(Institution).filter(Institution.id == institution_id).first()
    buffer_pct = inst.safety_buffer_pct if inst else 10.0

    raw_df = load_daily_demand_df(db, institution_id)
    if raw_df.empty:
        return []

    bundle = load_model_bundle(institution_id)
    if bundle is None and raw_df["sale_date"].nunique() >= 21:
        train_and_evaluate(db, institution_id)
        bundle = load_model_bundle(institution_id)

    items = db.query(MenuItem).filter(MenuItem.institution_id == institution_id).all()
    categories = {c.id: c.name for c in db.query(Category).all()}
    last_date = raw_df["sale_date"].max().date()

    # Clear upcoming forecasts for this institution to avoid stale duplicates
    db.query(DemandForecast).filter(
        DemandForecast.institution_id == institution_id,
        DemandForecast.forecast_date > last_date,
    ).delete()

    history = raw_df.copy()
    outputs = []
    model_used = bundle["best_model"] if bundle else "Weekday Average"
    std_err = bundle["residual_std"] if bundle else 5.0

    for d_offset in range(1, horizon_days + 1):
        target_date = last_date + timedelta(days=d_offset)
        target_ts = pd.Timestamp(target_date)
        dow = target_ts.dayofweek
        month = target_ts.month
        dom = target_ts.day
        is_wknd = 1 if dow >= 5 else 0

        new_rows = []
        for it in items:
            it_hist = history[history["menu_item_id"] == it.id].sort_values("sale_date")
            if it_hist.empty:
                continue
            hist_avg = float(it_hist["qty"].tail(30).mean())
            lag_1 = float(it_hist["qty"].iloc[-1])
            lag_7 = float(it_hist["qty"].iloc[-7]) if len(it_hist) >= 7 else hist_avg
            rolling_7 = float(it_hist["qty"].tail(7).mean())
            rolling_14 = float(it_hist["qty"].tail(14).mean())
            wd_slice = it_hist[it_hist["sale_date"].dt.dayofweek == dow]["qty"]
            wd_avg = float(wd_slice.mean()) if not wd_slice.empty else hist_avg

            if bundle and bundle.get("model") is not None:
                X = pd.DataFrame([{
                    "menu_item_id": it.id,
                    "category_id": it.category_id,
                    "price": it.selling_price,
                    "day_of_week": dow,
                    "month": month,
                    "day_of_month": dom,
                    "is_weekend": is_wknd,
                    "lag_1": lag_1,
                    "lag_7": lag_7,
                    "rolling_7": rolling_7,
                    "rolling_14": rolling_14,
                    "weekday_avg": wd_avg,
                }])
                pred = float(max(0.0, bundle["model"].predict(X)[0]))
            else:
                pred = max(0.0, wd_avg)

            lower = round(max(0.0, pred - 1.28 * std_err), 1)
            upper = round(pred + 1.28 * std_err, 1)
            rec_prep = int(np.ceil(pred * (1.0 + buffer_pct / 100.0)))

            db_fc = DemandForecast(
                institution_id=institution_id,
                menu_item_id=it.id,
                forecast_date=target_date,
                predicted_demand=round(pred, 1),
                lower_bound=lower,
                upper_bound=upper,
                historical_avg=round(hist_avg, 1),
                recommended_prep=rec_prep,
                model_used=model_used,
            )
            db.add(db_fc)
            new_rows.append({
                "sale_date": target_ts,
                "menu_item_id": it.id,
                "qty": pred,
                "price": it.selling_price,
                "category_id": it.category_id,
            })
            outputs.append({
                "menu_item_id": it.id,
                "menu_item_name": it.name,
                "category_name": categories.get(it.category_id, ""),
                "forecast_date": target_date.isoformat(),
                "predicted_demand": round(pred, 1),
                "lower_bound": lower,
                "upper_bound": upper,
                "historical_avg": round(hist_avg, 1),
                "recommended_prep": rec_prep,
                "model_used": model_used,
            })

        if new_rows:
            history = pd.concat([history, pd.DataFrame(new_rows)], ignore_index=True)

    db.commit()
    return outputs
