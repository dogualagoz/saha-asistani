"""Ortak şifre. Kullanıcı hesabı yoktur, şifreyi bilen telefon bir ay açık kalır."""

import hmac
import os
import time
from hashlib import sha256
from typing import Annotated

from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, StringConstraints

COOKIE = "saha_giris"
MONTH = 30 * 24 * 60 * 60


class Login(BaseModel):
    password: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


def password() -> bytes:
    value = os.environ.get("APP_PASSWORD", "").strip()
    if not value:  # Şifresi unutulmuş sunucu herkese açık kalmamalı
        raise HTTPException(503, "Sunucuda uygulama şifresi tanımlı değil.")
    return value.encode()


def session() -> bytes:
    """Şifre değişince eski oturumlar kendiliğinden kapanır."""
    return hmac.new(password(), b"saha-asistani", sha256).hexdigest().encode()


def require_login(request: Request) -> None:
    if not hmac.compare_digest(request.cookies.get(COOKIE, "").encode(), session()):
        raise HTTPException(401, "Şifre gerekiyor. Sayfayı yenileyip şifreyi yaz.")


def log_in(login: Login, request: Request, response: Response) -> None:
    if not hmac.compare_digest(login.password.encode(), password()):
        time.sleep(1)  # Art arda şifre denemeyi yavaşlatır
        raise HTTPException(401, "Şifre yanlış.")
    response.set_cookie(
        COOKIE,
        session().decode(),
        max_age=MONTH,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )
