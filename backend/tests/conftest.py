from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import auth, db
from app.config import settings

FIXTURES = Path(__file__).parent / "fixtures"
ADMIN_PASSWORD = "test-only-şifre"


@pytest.fixture(autouse=True)
def admin_settings(monkeypatch):
    """A known password and no leftover sessions, whatever backend/.env contains."""
    monkeypatch.setattr(settings, "admin_password", ADMIN_PASSWORD)
    auth.reset()


def login(client) -> None:
    """Send the admin token with every later request of this client."""
    r = client.post("/api/admin/login", json={"password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text
    client.headers["Authorization"] = f"Bearer {r.json()['token']}"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "media_dir", tmp_path / "media")
    db.configure("sqlite://")  # fresh in-memory database per test
    from app.main import create_app

    with TestClient(create_app()) as c:
        login(c)
        yield c


@pytest.fixture
def visitor(client):
    """Same app and database as `client`, but not logged in."""
    return TestClient(client.app)


@pytest.fixture
def event(client):
    r = client.post("/api/events", json={"name": "Test", "date": "2026-11-02", "guest_count": 89})
    assert r.status_code == 201
    return r.json()


def fixture_file(name: str, ctype: str = "image/jpeg"):
    return ("files", (name, (FIXTURES / name).read_bytes(), ctype))
