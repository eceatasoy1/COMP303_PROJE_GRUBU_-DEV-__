"""Talks to the FastAPI backend. One function per endpoint in API.md."""
import mimetypes
import os

import requests

BASE_URL = os.environ.get("QEVER_API_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = 30  # seconds
ZIP_TIMEOUT = 600  # a large event takes a while to pack


class ApiError(Exception):
    """The backend answered with an error or could not be reached."""


def _send(method: str, path: str, token: str | None = None, **kwargs) -> requests.Response:
    if token:
        kwargs["headers"] = {"Authorization": f"Bearer {token}"}
    try:
        response = requests.request(method, BASE_URL + path, **{"timeout": TIMEOUT, **kwargs})
    except requests.RequestException as err:
        raise ApiError("Backend'e ulaşılamıyor") from err
    if response.status_code == 401 and token:
        raise ApiError("Oturum sona erdi, yeniden giriş yap")
    if not response.ok:
        raise ApiError(f"Backend hatası ({response.status_code})")
    return response


def is_online() -> bool:
    try:
        return _send("GET", "/api/health").json() == {"status": "ok"}
    except (ApiError, ValueError):
        return False


# --- Admin ---
LOGIN_ERRORS = {
    401: "Şifre yanlış",
    429: "Çok fazla yanlış deneme, bir dakika sonra tekrar dene",
    503: "Yönetici şifresi backend'de ayarlanmamış",
}


def login(password: str) -> str:
    """Returns the session token that the admin functions below need."""
    try:
        response = requests.post(BASE_URL + "/api/admin/login", json={"password": password}, timeout=TIMEOUT)
    except requests.RequestException as err:
        raise ApiError("Backend'e ulaşılamıyor") from err
    if not response.ok:
        raise ApiError(LOGIN_ERRORS.get(response.status_code, f"Backend hatası ({response.status_code})"))
    return response.json()["token"]


def is_admin(token: str) -> bool:
    try:
        return _send("GET", "/api/admin/session", token).json() == {"admin": True}
    except (ApiError, ValueError):
        return False


def logout(token: str) -> None:
    _send("POST", "/api/admin/logout", token)


# --- Events ---
def get_events() -> list[dict]:
    return _send("GET", "/api/events").json()


def create_event(name: str, date: str | None, location: str | None, guest_count: int, token: str) -> dict:
    data = {"name": name, "date": date, "location": location, "guest_count": guest_count}
    return _send("POST", "/api/events", token, json=data).json()


def delete_event(event_id: int, token: str) -> None:
    _send("DELETE", f"/api/events/{event_id}", token)


def get_stats(event_id: int, token: str) -> dict:
    return _send("GET", f"/api/events/{event_id}/stats", token).json()


# --- Photos ---
def get_photos(event_id: int, quality: str | None = None, sort: str = "newest") -> list[dict]:
    params = {"sort": sort}
    if quality:
        params["quality"] = quality
    return _send("GET", f"/api/events/{event_id}/photos", params=params).json()


def upload_photo(event_id: int, filename: str, content: bytes, token: str) -> dict:
    """Returns {"uploaded": [...], "failed": [...]}."""
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    files = {"files": (filename, content, content_type)}
    return _send("POST", f"/api/events/{event_id}/photos", token, files=files).json()


def delete_photo(photo_id: int, token: str) -> None:
    _send("DELETE", f"/api/photos/{photo_id}", token)


def download_photo(photo_id: int) -> bytes:
    """Full-size photo without private metadata such as the location."""
    return _send("GET", f"/api/photos/{photo_id}/download").content


def download_event(event_id: int) -> bytes:
    """ZIP file with all photos of the event."""
    return _send("GET", f"/api/events/{event_id}/download", timeout=ZIP_TIMEOUT).content


def get_image(url: str) -> bytes:
    """`url` is the relative address from the API, such as /media/1/photo.jpg."""
    return _send("GET", url).content
