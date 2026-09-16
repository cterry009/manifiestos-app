"""Autenticación por sesión con cookie httponly.

Un solo admin se crea automáticamente al arrancar si no hay usuarios y están
definidas ADMIN_USERNAME/ADMIN_PASSWORD; usuarios adicionales se agregan con
`python create_user.py <usuario> <password>`. El webhook de WhatsApp y el
scheduler de alertas SOAT NO pasan por este módulo — tienen su propio
mecanismo de confianza y no son accedidos desde un navegador.
"""
import os
from typing import Optional

import bcrypt
from fastapi import Cookie, HTTPException, Request, Response

import db

SESSION_COOKIE_NAME = "manifiestos_session"
SESSION_TTL_SECONDS = 30 * 24 * 3600


def _cookie_secure() -> bool:
    return os.environ.get("COOKIE_SECURE", "true").lower() != "false"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def bootstrap_admin():
    username = os.environ.get("ADMIN_USERNAME")
    password = os.environ.get("ADMIN_PASSWORD")
    if not (username and password):
        return
    if db.count_users() > 0:
        return
    db.create_user(username, hash_password(password))


def login(username: str, password: str) -> Optional[dict]:
    user = db.get_user_by_username(username)
    if not user or not verify_password(password, user["password_hash"]):
        return None
    return user


def set_session_cookie(response: Response, usuario_id: int) -> None:
    token = db.create_session(usuario_id, SESSION_TTL_SECONDS)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=_cookie_secure(),
        max_age=SESSION_TTL_SECONDS,
        path="/",
    )


def clear_session_cookie(request: Request, response: Response) -> None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if token:
        db.delete_session(token)
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")


def get_current_user(session: Optional[str] = Cookie(default=None, alias=SESSION_COOKIE_NAME)) -> dict:
    if not session:
        raise HTTPException(status_code=401, detail="No autenticado")
    user = db.get_user_by_session(session)
    if not user:
        raise HTTPException(status_code=401, detail="Sesión inválida o expirada")
    return user
