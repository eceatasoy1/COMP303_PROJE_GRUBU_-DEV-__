"""/api/admin: login, session check and logout."""
from fastapi import APIRouter, Depends

from app import auth
from app.schemas import AdminLogin, AdminSession, AdminToken

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/login", response_model=AdminToken)
def login(body: AdminLogin):
    return AdminToken(token=auth.login(body.password))


@router.get("/session", response_model=AdminSession)
def session(_: str = Depends(auth.require_admin)):
    return AdminSession(admin=True)


@router.post("/logout", response_model=AdminSession)
def logout(token: str = Depends(auth.require_admin)):
    auth.logout(token)
    return AdminSession(admin=False)
