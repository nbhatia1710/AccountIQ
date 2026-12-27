from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_pages():
    assert client.get("/api/health").status_code == 200
    for path in ["/", "/accounts", "/research", "/icp", "/matrix", "/signals", "/outreach", "/campaigns", "/analytics", "/reports", "/settings"]:
        resp = client.get(path)
        assert resp.status_code == 200, f"Failed on {path}"


def test_end_to_end_account_workflow():
    # 1. List seeded accounts
    accs = client.get("/api/accounts").json()
    assert len(accs) >= 25
    first_id = accs[0]["id"]

    # 2. Detail page & score
    assert client.get(f"/accounts/{first_id}").status_code == 200
    score = client.get(f"/api/accounts/{first_id}/score").json()
    assert "total_score" in score

    # 3. Run demo research job
    job_resp = client.post("/api/research/jobs", json={"company_ids": [first_id], "depth": "quick"})
    assert job_resp.status_code == 201
    assert job_resp.json()[0]["status"] == "completed"

    # 4. Generate strategy & outreach
    strat = client.post(f"/api/accounts/{first_id}/strategy/generate")
    assert strat.status_code == 200
    outreach = client.post(f"/api/accounts/{first_id}/outreach/generate")
    assert outreach.status_code == 200
    assert outreach.json()["quality_score"] > 0

    # 5. Generate PDF report
    rep = client.post(f"/api/accounts/{first_id}/reports?report_type=one_pager")
    assert rep.status_code == 200
    rep_id = rep.json()["id"]
    dl = client.get(f"/api/reports/{rep_id}/download")
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"

    # 6. CSV export
    csv_resp = client.get("/api/accounts/export")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
