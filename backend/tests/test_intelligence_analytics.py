"""Tests for recurring complaint clustering and dashboard analytics."""
from tests.conftest import auth_headers, login_token


def test_recurring_issue_detection_and_analytics(client):
    res1_token = login_token(client, "res1@test.io", "Resident@123")
    mgr_token = login_token(client, "mgr@test.io", "Manager@123")

    # Submit two very similar plumbing complaints in the same block (Block Alpha)
    client.post(
        "/api/complaints",
        json={
            "title": "Kitchen sink pipe leaking",
            "description": "The kitchen sink drain pipe is leaking water under the cabinet.",
            "auto_assign": True,
        },
        headers=auth_headers(res1_token),
    )
    client.post(
        "/api/complaints",
        json={
            "title": "Kitchen sink pipe leak again",
            "description": "Under-sink kitchen drain pipe is leaking water into the cabinet floor.",
            "auto_assign": True,
        },
        headers=auth_headers(res1_token),
    )

    rec = client.get("/api/analytics/recurring?window_days=7&similarity_threshold=0.25", headers=auth_headers(mgr_token))
    assert rec.status_code == 200
    data = rec.json()
    assert data["total_clusters"] >= 1
    assert data["clusters"][0]["category"] == "Plumbing"
    assert data["clusters"][0]["complaint_count"] >= 2

    an = client.get("/api/analytics/manager", headers=auth_headers(mgr_token))
    assert an.status_code == 200
    assert an.json()["kpis"]["total_complaints"] == 2
