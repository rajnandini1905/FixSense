"""Tests for trained ML model inference, urgency separation, and evaluation artifacts."""
from tests.conftest import auth_headers, login_token


def test_ml_predict_categories_and_urgency(client):
    token = login_token(client, "res1@test.io", "Resident@123")

    # Electrical critical hazard
    r1 = client.post(
        "/api/ml/predict",
        json={
            "title": "Sparking bedroom socket",
            "description": "The wall socket is sparking with a burning smell and tripped the main breaker.",
        },
        headers=auth_headers(token),
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["predicted_category"] == "Electrical"
    assert b1["urgency"] == "Critical"
    assert b1["confidence"] > 0.3

    # Pest control low/medium priority
    r2 = client.post(
        "/api/ml/predict",
        json={
            "title": "Ants in kitchen pantry",
            "description": "A line of sugar ants keeps appearing around the food storage cabinets.",
        },
        headers=auth_headers(token),
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["predicted_category"] == "Pest Control"
    assert b2["urgency"] in ("Low", "Medium")


def test_ml_evaluation_report_endpoint_manager_only(client):
    res_token = login_token(client, "res1@test.io", "Resident@123")
    mgr_token = login_token(client, "mgr@test.io", "Manager@123")

    assert client.get("/api/ml/evaluation", headers=auth_headers(res_token)).status_code == 403

    ev = client.get("/api/ml/evaluation", headers=auth_headers(mgr_token))
    assert ev.status_code == 200
    report = ev.json()
    model_names = [m["name"] for m in report["models"]]
    assert any("Naive Bayes" in n for n in model_names)
    assert any("SVM" in n or "Support Vector" in n for n in model_names)
    assert all("Logistic" not in n for n in model_names)
