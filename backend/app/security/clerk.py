"""Clerk session-token verification helpers."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import jwt
from jwt import InvalidTokenError, PyJWKClient

from app.config import get_settings


class ClerkAuthError(Exception):
    """Raised when a Clerk session token is invalid."""


def _normalize_origin(value: str) -> str:
    """Normalize origins for strict azp comparison."""
    return value.strip().rstrip("/")


def _normalize_public_key(value: str) -> str:
    """Normalize PEM keys copied from env files."""
    return value.strip().replace("\\n", "\n")


@lru_cache(maxsize=16)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    """Reuse JWKS clients across requests."""
    return PyJWKClient(jwks_url)


def _build_jwks_url(issuer: str) -> str:
    """Build a JWKS URL from a Clerk issuer."""
    return issuer.rstrip("/") + "/.well-known/jwks.json"


def decode_clerk_session_token(token: str) -> dict[str, Any]:
    """Verify and decode a Clerk session token."""
    settings = get_settings()

    try:
        header = jwt.get_unverified_header(token)
        claims = jwt.decode(token, options={"verify_signature": False})
    except InvalidTokenError as error:
        raise ClerkAuthError("Malformed Clerk session token") from error

    algorithm = header.get("alg")
    if algorithm != "RS256":
        raise ClerkAuthError("Unsupported Clerk token algorithm")

    issuer = claims.get("iss")
    if not isinstance(issuer, str) or not issuer.startswith("https://"):
        raise ClerkAuthError("Invalid Clerk token issuer")

    jwt_key = _normalize_public_key(settings.clerk_jwt_key) if settings.clerk_jwt_key else ""

    try:
        if jwt_key:
            decoded = jwt.decode(
                token,
                jwt_key,
                algorithms=["RS256"],
                issuer=issuer,
                options={"require": ["exp", "nbf", "iss", "sid", "sub"]},
            )
        else:
            jwks_source = settings.clerk_frontend_api_url or issuer
            signing_key = _get_jwks_client(
                _build_jwks_url(jwks_source)
            ).get_signing_key_from_jwt(token)
            decoded = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=issuer,
                options={"require": ["exp", "nbf", "iss", "sid", "sub"]},
            )
    except InvalidTokenError as error:
        raise ClerkAuthError("Invalid Clerk session token") from error

    azp = decoded.get("azp")
    authorized_parties = {
        _normalize_origin(origin) for origin in settings.clerk_authorized_parties_list
    }
    if isinstance(azp, str) and authorized_parties and _normalize_origin(azp) not in authorized_parties:
        raise ClerkAuthError("Invalid Clerk authorized party")

    if decoded.get("sts") == "pending":
        raise ClerkAuthError("Pending Clerk session is not allowed")

    return decoded
