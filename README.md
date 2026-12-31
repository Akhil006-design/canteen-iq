# CanteenIQ

**Predict Demand. Reduce Waste. Serve Smarter.**

CanteenIQ is an AI-powered smart canteen management, demand forecasting, and food waste intelligence platform designed for colleges, universities, and institutional cafeterias.

## Key Features

- **Public Marketing Website** — Responsive landing page showcasing CanteenIQ's problem/solution, core capabilities, workflow, and FAQ.
- **Role-Based Authentication** — JWT authentication with bcrypt password hashing supporting Administrator, Kitchen Manager, Management, and read-only Student roles.
- **Executive Dashboard** — Real database-backed KPIs, revenue trends, category contribution, peak-hour demand distribution, and automated operational insights.
- **AI Demand Forecasting** — Compares 7-day Moving Average and Weekday Average baselines against Random Forest Regressor and Gradient Boosting Regressor on a chronological 14-day held-out test split (MAE, RMSE, safe MAPE).
- **Menu Management** — Full CRUD with search, availability toggling, pricing, and 30-day item performance.
- **Inventory Intelligence** — Stock tracking, min/max thresholds, low-stock alerts, manual adjustments, and movement history.
- **Food Waste Analytics** — Distinguishes leftover surplus from actually discarded food with monetary cost estimates.
- **Sales & Revenue** — Transaction history, payment method breakdown, and date-window filtering.
- **What-If Simulator** — Hypothetical scenario modeling for demand, prep, pricing, ingredient cost, and safety buffer without altering live records.
- **Reports & Exports** — Downloadable CSV and branded PDF reports.
- **Student Menu** — Separate read-only interface displaying today's menu, prices, and availability.

## Demo Accounts

All demo data is clearly labeled **DEMO DATA** (90 days of internally consistent synthetic Indian college canteen records in INR).

| Role | Email | Password |
| :--- | :--- | :--- |
| Administrator | `admin@canteeniq.demo` | `Admin@123` |
| Kitchen Manager | `kitchen@canteeniq.demo` | `Kitchen@123` |
| Management | `management@canteeniq.demo` | `Manage@123` |
| Student | `student@canteeniq.demo` | `Student@123` |

## Running Locally

### 1. Backend (FastAPI)

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

API docs will be available at `http://localhost:8000/docs`.

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser.

## Limitations & Methodology

- The built-in ML pipeline evaluates strictly on a chronological held-out split (`test_days = 14`). It never reports training accuracy as forecasting accuracy.
- At least 21 days of sales history are required for ML evaluation; otherwise, the system falls back to baseline weekday averages.
- SQLite is used by default for local development. Switch `DATABASE_URL` in `.env` for PostgreSQL in production.
