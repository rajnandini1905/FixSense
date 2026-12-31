"""Tests for complaint submission, isolation, assignment, and strict lifecycle transitions."""
from tests.conftest import auth_headers, login_token


def test_full_complaint_lifecycle_and_data_isolation(client):
    res1_token = login_token(client, "res1@test.io", "Resident@123")
    res2_token = login_token(client, "res2@test.io", "Resident@123")
    plumber_token = login_token(client, "plumber@test.io", "Staff@123")
    elec_token = login_token(client, "electrician@test.io", "Staff@123")

    # Resident 1 submits a plumbing complaint
    create_res = client.post(
        "/api/complaints",
        json={
            "title": "Kitchen sink pipe leaking badly",
            "description": "The kitchen sink drain pipe is leaking steadily and soaking the cabinet floor.",
            "auto_assign": True,
        },
        headers=auth_headers(res1_token),
    )
    assert create_res.status_code == 201, create_res.text
    c = create_res.json()
    cid = c["id"]

    assert c["predicted_category"] == "Plumbing"
    assert c["urgency"] in ("High", "Critical")
    # Smart auto-assignment should pick Plumber Pete
    assert c["status"] == "Assigned"
    assert c["assigned_staff_name"] == "Plumber Pete"

    # Resident 2 CANNOT view Resident 1's complaint
    assert client.get(f"/api/complaints/{cid}", headers=auth_headers(res2_token)).status_code == 403
    # Electrician CANNOT view Plumber's assigned complaint
    assert client.get(f"/api/complaints/{cid}", headers=auth_headers(elec_token)).status_code == 403

    # Invalid transition: Plumber cannot jump directly from Assigned -> Closed
    bad_tr = client.patch(
        f"/api/complaints/{cid}/status",
        json={"status": "Closed"},
        headers=auth_headers(plumber_token),
    )
    assert bad_tr.status_code == 403

    # Invalid transition: Plumber cannot jump Assigned -> Resolved directly
    skip_tr = client.patch(
        f"/api/complaints/{cid}/status",
        json={"status": "Resolved"},
        headers=auth_headers(plumber_token),
    )
    assert skip_tr.status_code == 400

    # Valid: Assigned -> In Progress
    prog = client.patch(
        f"/api/complaints/{cid}/status",
        json={"status": "In Progress", "note": "On-site replacing washer"},
        headers=auth_headers(plumber_token),
    )
    assert prog.status_code == 200
    assert prog.json()["status"] == "In Progress"

    # Valid: In Progress -> Resolved
    resolved = client.patch(
        f"/api/complaints/{cid}/status",
        json={"status": "Resolved", "resolution_notes": "Replaced elbow joint and pressure tested."},
        headers=auth_headers(plumber_token),
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "Resolved"

    # Resident reopens unresolved complaint
    reopen = client.post(
        f"/api/complaints/{cid}/reopen",
        json={"reason": "Drip returned after two hours of water flow."},
        headers=auth_headers(res1_token),
    )
    assert reopen.status_code == 200
    assert reopen.json()["status"] == "Submitted"
    assert reopen.json()["reopen_count"] == 1
    assert reopen.json()["is_disputed"] is True
