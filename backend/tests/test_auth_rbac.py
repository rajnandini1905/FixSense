"""Tests for JWT authentication, password security, and role-based access control."""
from tests.conftest import auth_headers, login_token


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["ml_model_loaded"] is True


def test_login_valid_and_invalid(client):
    ok = client.post("/api/auth/login", json={"email": "mgr@test.io", "password": "Manager@123"})
    assert ok.status_code == 200
    data = ok.json()
    assert "access_token" in data
    assert "password_hash" not in data["user"]
    assert data["user"]["role"] == "manager"

    bad = client.post("/api/auth/login", json={"email": "mgr@test.io", "password": "WrongPassword"})
    assert bad.status_code == 401


def test_protected_endpoint_rejects_missing_or_bad_token(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/complaints", headers={"Authorization": "Bearer fake.jwt.token"}).status_code == 401


def test_only_manager_can_create_accounts_and_blocks(client):
    res_token = login_token(client, "res1@test.io", "Resident@123")
    staff_token = login_token(client, "plumber@test.io", "Staff@123")
    mgr_token = login_token(client, "mgr@test.io", "Manager@123")

    block_payload = {"name": "Block Gamma", "code": "BLK-C", "floors": 6, "total_units": 24}
    assert client.post("/api/blocks", json=block_payload, headers=auth_headers(res_token)).status_code == 403
    assert client.post("/api/blocks", json=block_payload, headers=auth_headers(staff_token)).status_code == 403

    created_blk = client.post("/api/blocks", json=block_payload, headers=auth_headers(mgr_token))
    assert created_blk.status_code == 201
    blk_id = created_blk.json()["id"]

    new_res = {
        "email": "newres@test.io",
        "full_name": "New Resident",
        "password": "Password@123",
        "block_id": blk_id,
        "unit_number": "C-101",
    }
    assert client.post("/api/users/residents", json=new_res, headers=auth_headers(res_token)).status_code == 403
    ok_res = client.post("/api/users/residents", json=new_res, headers=auth_headers(mgr_token))
    assert ok_res.status_code == 201
    assert "password_hash" not in ok_res.json()
