"""Pytest fixtures providing an isolated test database and FastAPI TestClient."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Use isolated in-memory SQLite for automated tests so tests run deterministically
# without requiring external database credentials during CI.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-fixsense-pytest-suite-only"

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import ApartmentBlock, MaintenanceStaff, Resident, User, UserRole
from app.services.ml_inference import ml_service


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    try:
        # Seed minimal fixtures
        manager = User(
            email="mgr@test.io",
            full_name="Test Manager",
            password_hash=hash_password("Manager@123"),
            role=UserRole.MANAGER,
            is_active=True,
        )
        db.add(manager)

        block_a = ApartmentBlock(name="Block Alpha", code="BLK-A", floors=10, total_units=40)
        block_b = ApartmentBlock(name="Block Beta", code="BLK-B", floors=8, total_units=32)
        db.add_all([block_a, block_b])
        db.flush()

        res1_user = User(
            email="res1@test.io",
            full_name="Resident One",
            password_hash=hash_password("Resident@123"),
            role=UserRole.RESIDENT,
            is_active=True,
        )
        res2_user = User(
            email="res2@test.io",
            full_name="Resident Two",
            password_hash=hash_password("Resident@123"),
            role=UserRole.RESIDENT,
            is_active=True,
        )
        db.add_all([res1_user, res2_user])
        db.flush()

        res1 = Resident(user_id=res1_user.id, block_id=block_a.id, unit_number="A-101")
        res2 = Resident(user_id=res2_user.id, block_id=block_b.id, unit_number="B-202")
        db.add_all([res1, res2])

        staff1_user = User(
            email="plumber@test.io",
            full_name="Plumber Pete",
            password_hash=hash_password("Staff@123"),
            role=UserRole.STAFF,
            is_active=True,
        )
        staff2_user = User(
            email="electrician@test.io",
            full_name="Electrician Eve",
            password_hash=hash_password("Staff@123"),
            role=UserRole.STAFF,
            is_active=True,
        )
        db.add_all([staff1_user, staff2_user])
        db.flush()

        staff1 = MaintenanceStaff(
            user_id=staff1_user.id,
            employee_code="EMP-01",
            primary_category="Plumbing",
            expertise_categories=["Plumbing"],
            is_available=True,
            max_active_tasks=5,
        )
        staff2 = MaintenanceStaff(
            user_id=staff2_user.id,
            employee_code="EMP-02",
            primary_category="Electrical",
            expertise_categories=["Electrical"],
            is_available=True,
            max_active_tasks=5,
        )
        db.add_all([staff1, staff2])
        db.commit()
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    ml_service.load()

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def login_token(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
