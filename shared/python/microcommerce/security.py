from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass
from typing import Any, cast


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _unb64(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def hash_password(password: str, salt: str | None = None) -> str:
    actual_salt = salt or _b64(os.urandom(16))
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), actual_salt.encode("utf-8"), 210_000)
    return f"pbkdf2_sha256${actual_salt}${_b64(digest)}"


def verify_password(password: str, password_hash: str) -> bool:
    algorithm, salt, expected = password_hash.split("$", 2)
    if algorithm != "pbkdf2_sha256":
        return False
    candidate = hash_password(password, salt).split("$", 2)[2]
    return hmac.compare_digest(candidate, expected)


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenService:
    def __init__(self, secret: str) -> None:
        self.secret = secret.encode("utf-8")

    def issue(self, subject: str, role: str, ttl_seconds: int = 900) -> TokenPair:
        now = int(time.time())
        access = self._encode({"sub": subject, "role": role, "type": "access", "iat": now, "exp": now + ttl_seconds})
        refresh = self._encode({"sub": subject, "role": role, "type": "refresh", "iat": now, "exp": now + 604_800})
        return TokenPair(access_token=access, refresh_token=refresh)

    def verify(self, token: str, expected_type: str = "access") -> dict[str, Any]:
        header, payload, signature = token.split(".")
        signed = f"{header}.{payload}".encode("ascii")
        expected = _b64(hmac.new(self.secret, signed, hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid token signature")
        claims = cast(dict[str, Any], json.loads(_unb64(payload).decode("utf-8")))
        if claims.get("type") != expected_type:
            raise ValueError("Invalid token type")
        if int(claims["exp"]) < int(time.time()):
            raise ValueError("Token expired")
        return claims

    def _encode(self, payload: dict[str, Any]) -> str:
        header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
        body = _b64(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        signature = _b64(hmac.new(self.secret, f"{header}.{body}".encode("ascii"), hashlib.sha256).digest())
        return f"{header}.{body}.{signature}"
