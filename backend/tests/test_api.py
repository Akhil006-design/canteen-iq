from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _login(email: str, password: str) -> str:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_student_menu_public():
    r = client.get("/api/student/menu")
    assert r.status_code == 200
    assert len(r.json()) >= 10


def test_student_blocked_from_admin_dashboard():
    token = _login("student@canteeniq.demo", "Student@123")
    r = client.get("/api/dashboard/overview", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403


def test_admin_dashboard_and_forecasts():
    token = _login("admin@canteeniq.demo", "Admin@123")
    headers = {"Authorization": f"Bearer {token}"}

    r = client.get("/api/dashboard/overview?days=30", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["kpis"]["total_orders"] > 0
    assert data["kpis"]["period_revenue"] > 0

    rf = client.get("/api/forecasts?horizon=7", headers=headers)
    assert rf.status_code == 200
    assert len(rf.json()["forecasts"]) > 0

    rw = client.post("/api/simulator/what-if", json={"demand_change_pct": 10}, headers=headers)
    assert rw.status_code == 200
    assert "baseline" in rw.json() and "simulated" in rw.json()

    rc = client.get("/api/reports/csv?report_type=sales", headers=headers)
    assert rc.status_code == 200
    assert "Transaction Ref" in rc.text
