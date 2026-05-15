"""JWT authentication — token issuance and verification middleware."""

import hashlib
import hmac
import json
import time
import secrets
from base64 import urlsafe_b64encode, urlsafe_b64decode

import logging

logger = logging.getLogger("fish_monitoring")

# Default secret — override with env var in production
_JWT_SECRET = secrets.token_hex(32)
_JWT_VALID_SECONDS = 86400  # 24 hours


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# Simple in-memory user store (replace with DB later)
_DEFAULT_USERS = {
    "admin": {
        "password_hash": _hash_password("admin123"),
        "role": "admin",
    },
    "operator": {
        "password_hash": _hash_password("operator123"),
        "role": "operator",
    },
}


def _base64url_encode(data: bytes) -> str:
    return urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _base64url_decode(s: str) -> bytes:
    padding = 4 - len(s) % 4
    if padding != 4:
        s += "=" * padding
    return urlsafe_b64decode(s)


def create_token(username: str, role: str) -> str:
    """Create a signed JWT token."""
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": username,
        "role": role,
        "iat": int(time.time()),
        "exp": int(time.time()) + _JWT_VALID_SECONDS,
    }
    header_b64 = _base64url_encode(json.dumps(header, separators=(",", ":")).encode())
    payload_b64 = _base64url_encode(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{header_b64}.{payload_b64}"
    sig = hmac.new(_JWT_SECRET.encode(), signing_input.encode(), hashlib.sha256).digest()
    sig_b64 = _base64url_encode(sig)
    return f"{signing_input}.{sig_b64}"


def verify_token(token: str) -> dict | None:
    """Verify a JWT token and return payload if valid."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}"
        expected_sig = hmac.new(_JWT_SECRET.encode(), signing_input.encode(), hashlib.sha256).digest()
        actual_sig = _base64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        payload = json.loads(_base64url_decode(payload_b64))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None


def authenticate(username: str, password: str) -> dict | None:
    """Verify credentials and return user info if valid."""
    user = _DEFAULT_USERS.get(username)
    if not user:
        return None
    if user["password_hash"] != _hash_password(password):
        return None
    return {"username": username, "role": user["role"]}
