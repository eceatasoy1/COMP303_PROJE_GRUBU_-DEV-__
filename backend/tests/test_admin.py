"""Visitors may only read; everything else needs the admin login."""
import pytest

from app import auth
from app.config import settings
from tests.conftest import ADMIN_PASSWORD, fixture_file


def try_login(client, password):
    return client.post("/api/admin/login", json={"password": password})


def test_visitor_can_read_photos(client, visitor, event):
    client.post(f"/api/events/{event['id']}/photos", files=[fixture_file("sharp.jpg")])
    assert visitor.get("/api/events").json()[0]["id"] == event["id"]
    photo = visitor.get(f"/api/events/{event['id']}/photos").json()[0]
    assert visitor.get(photo["url"]).status_code == 200


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}])
def test_visitor_cannot_change_anything(client, visitor, event, headers):
    eid = event["id"]
    pid = client.post(f"/api/events/{eid}/photos", files=[fixture_file("sharp.jpg")]).json()["uploaded"][0]["id"]
    responses = [
        visitor.post("/api/events", json={"name": "X"}, headers=headers),
        visitor.delete(f"/api/events/{eid}", headers=headers),
        visitor.post(f"/api/events/{eid}/photos", files=[fixture_file("dark.jpg")], headers=headers),
        visitor.delete(f"/api/photos/{pid}", headers=headers),
        visitor.get(f"/api/events/{eid}/stats", headers=headers),
        visitor.get("/api/admin/session", headers=headers),
    ]
    assert [r.status_code for r in responses] == [401] * 6
    assert len(visitor.get("/api/events").json()) == 1
    assert len(visitor.get(f"/api/events/{eid}/photos").json()) == 1


def test_wrong_password(visitor):
    r = try_login(visitor, "yanlış")
    assert r.status_code == 401 and r.json() == {"detail": "Wrong password"}


def test_login_off_without_password(visitor, monkeypatch):
    monkeypatch.setattr(settings, "admin_password", "")
    assert try_login(visitor, "").status_code == 503


def test_too_many_attempts(visitor, monkeypatch):
    for _ in range(settings.login_max_attempts):
        assert try_login(visitor, "x").status_code == 401
    assert try_login(visitor, ADMIN_PASSWORD).status_code == 429
    monkeypatch.setattr(auth, "_blocked_until", 0.0)  # the block is over
    assert try_login(visitor, ADMIN_PASSWORD).status_code == 200


def test_logout_ends_session(client):
    assert client.get("/api/admin/session").status_code == 200
    assert client.post("/api/admin/logout").status_code == 200
    assert client.get("/api/admin/session").status_code == 401


def test_session_expires(visitor, monkeypatch):
    monkeypatch.setattr(settings, "admin_session_hours", 0)
    token = try_login(visitor, ADMIN_PASSWORD).json()["token"]
    r = visitor.get("/api/admin/session", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_delete_event_removes_photos_and_files(client, event):
    eid = event["id"]
    pid = client.post(f"/api/events/{eid}/photos", files=[fixture_file("sharp.jpg")]).json()["uploaded"][0]["id"]
    other = client.post("/api/events", json={"name": "Other"}).json()["id"]
    client.post(f"/api/events/{other}/photos", files=[fixture_file("dark.jpg")])

    assert client.delete(f"/api/events/{eid}").json() == {"deleted": True}
    assert client.get(f"/api/photos/{pid}").status_code == 404
    assert not (settings.media_dir / str(eid)).exists()
    assert [e["id"] for e in client.get("/api/events").json()] == [other]
    assert (settings.media_dir / str(other) / "dark.jpg").exists()
    assert client.delete(f"/api/events/{eid}").status_code == 404
