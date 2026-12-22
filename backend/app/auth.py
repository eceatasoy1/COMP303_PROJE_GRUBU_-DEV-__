"""Admin login: one password, random session tokens kept in memory."""
import hmac
import secrets
import threading
import time

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings

_lock = threading.Lock()
_sessions: dict[str, float] = {}  # token -> expiry (monotonic seconds)
_failures = 0
_blocked_until = 0.0
_bearer = HTTPBearer(auto_error=False)


def reset() -> None:
    """Forget all sessions and failed attempts (used by tests)."""
    global _failures, _blocked_until
    with _lock:
        _sessions.clear()
        _failures, _blocked_until = 0, 0.0


def login(password: str) -> str:
    """Return a new session token, or raise 401 / 429 / 503."""
    global _failures, _blocked_until
    if not settings.admin_password:
        raise HTTPException(status_code=503, detail="Admin login is not configured")
    with _lock:
        now = time.monotonic()
        if now < _blocked_until:
            raise HTTPException(status_code=429, detail="Too many attempts")
        if not hmac.compare_digest(password.encode(), settings.admin_password.encode()):
            _failures += 1
            if _failures >= settings.login_max_attempts:
                _failures, _blocked_until = 0, now + settings.login_block_seconds
            raise HTTPException(status_code=401, detail="Wrong password")
        _failures = 0
        for old in [t for t, expiry in _sessions.items() if expiry <= now]:
            del _sessions[old]
        token = secrets.token_urlsafe(32)
        _sessions[token] = now + settings.admin_session_hours * 3600
        return token


def logout(token: str) -> None:
    with _lock:
        _sessions.pop(token, None)


def require_admin(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> str:
    """Dependency for admin-only routes; returns the valid token."""
    if credentials:
        with _lock:
            if _sessions.get(credentials.credentials, 0.0) > time.monotonic():
                return credentials.credentials
    raise HTTPException(
        status_code=401, detail="Admin login required", headers={"WWW-Authenticate": "Bearer"}
    )
