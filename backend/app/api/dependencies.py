"""
API dependencies - shared across routes.

Provides database sessions, auth verification, and common utilities.
"""

import uuid
from typing import Optional

import httpx
from fastapi import Cookie, Depends, HTTPException, Header, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.session import get_db
from app.models.user import User
from app.logging_config import get_logger
from app.security.clerk import ClerkAuthError, decode_clerk_session_token

logger = get_logger(__name__)
settings = get_settings()


async def get_current_user(
    authorization: Optional[str] = Header(None),
    session_token: Optional[str] = Cookie(None, alias="__session"),
    x_clerk_user_email: Optional[str] = Header(None),
    x_clerk_user_name: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Verify auth token and return current user.

    In development mode, returns or creates a test user.
    In production, validates the Clerk JWT token.
    """
    token = _extract_session_token(authorization, session_token)

    if not token:
        if settings.is_development:
            return await _get_or_create_dev_user(db)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing session token",
        )

    try:
        claims = decode_clerk_session_token(token)
        return await _get_or_create_clerk_user(
            db=db,
            external_id=str(claims["sub"]),
            hinted_email=x_clerk_user_email,
            hinted_name=x_clerk_user_name,
        )
    except ClerkAuthError as error:
        logger.warning("Clerk token verification failed", error=str(error))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
        ) from error
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Auth verification failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
        )


def _extract_session_token(
    authorization: Optional[str],
    session_token: Optional[str],
) -> Optional[str]:
    """Read a Clerk session token from either header or cookie."""
    if authorization and authorization.startswith("Bearer "):
        return authorization.replace("Bearer ", "", 1).strip() or None
    if session_token:
        return session_token.strip() or None
    return None


async def _get_or_create_dev_user(db: AsyncSession) -> User:
    """Get or create a development user for testing."""
    dev_email = "dev@memoryrevival.test"
    result = await db.execute(select(User).where(User.email == dev_email))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            id=uuid.uuid4(),
            email=dev_email,
            name="Dev User",
            external_id="dev_user_001",
        )
        db.add(user)
        await db.flush()
        logger.info("Created development user", email=dev_email)

    return user


async def _get_or_create_clerk_user(
    db: AsyncSession,
    external_id: str,
    hinted_email: Optional[str],
    hinted_name: Optional[str],
) -> User:
    """Load or create a local user record for a verified Clerk identity."""
    result = await db.execute(select(User).where(User.external_id == external_id))
    user = result.scalar_one_or_none()

    profile = await _resolve_clerk_profile(
        external_id=external_id,
        hinted_email=hinted_email,
        hinted_name=hinted_name,
    )
    email = profile["email"] or _fallback_email(external_id)
    name = profile["name"]

    if user:
        user.email = await _resolve_unique_email(db, email, external_id, current_user_id=user.id)
        if name:
            user.name = name
        return user

    user = User(
        id=uuid.uuid4(),
        email=await _resolve_unique_email(db, email, external_id),
        name=name,
        external_id=external_id,
    )
    db.add(user)
    await db.flush()
    logger.info("Created Clerk-backed user", external_id=external_id, email=user.email)
    return user


async def _resolve_unique_email(
    db: AsyncSession,
    email: str,
    external_id: str,
    current_user_id: uuid.UUID | None = None,
) -> str:
    """Avoid unique-email collisions from spoofed or stale profile data."""
    result = await db.execute(select(User).where(User.email == email))
    existing = result.scalar_one_or_none()
    if not existing:
        return email
    if existing.external_id == external_id or existing.id == current_user_id:
        return email
    return _fallback_email(external_id)


def _fallback_email(external_id: str) -> str:
    """Generate a stable placeholder email for local user records."""
    return f"{external_id}@users.memoryrevival.invalid"


async def _resolve_clerk_profile(
    external_id: str,
    hinted_email: Optional[str],
    hinted_name: Optional[str],
) -> dict[str, Optional[str]]:
    """Resolve an email and display name for the authenticated Clerk user."""
    email = (hinted_email or "").strip() or None
    name = (hinted_name or "").strip() or None

    if email and name:
        return {"email": email, "name": name}

    fetched = await _fetch_clerk_profile(external_id)
    return {
        "email": email or fetched.get("email"),
        "name": name or fetched.get("name"),
    }


async def _fetch_clerk_profile(external_id: str) -> dict[str, Optional[str]]:
    """Fetch the user's profile from Clerk when a local record does not exist yet."""
    if not settings.clerk_secret_key:
        return {"email": None, "name": None}

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"https://api.clerk.com/v1/users/{external_id}",
                headers={"Authorization": f"Bearer {settings.clerk_secret_key}"},
            )
            response.raise_for_status()
    except Exception as error:
        logger.warning(
            "Failed to fetch Clerk user profile",
            external_id=external_id,
            error=str(error),
        )
        return {"email": None, "name": None}

    payload = response.json()
    email = _extract_primary_email(payload)
    first_name = (payload.get("first_name") or "").strip()
    last_name = (payload.get("last_name") or "").strip()
    username = (payload.get("username") or "").strip()
    name = " ".join(part for part in [first_name, last_name] if part).strip() or username or None

    return {"email": email, "name": name}


def _extract_primary_email(payload: dict) -> Optional[str]:
    """Extract the primary email from Clerk's backend user payload."""
    primary_id = payload.get("primary_email_address_id")
    email_addresses = payload.get("email_addresses") or []

    for address in email_addresses:
        if address.get("id") == primary_id and address.get("email_address"):
            return str(address["email_address"]).strip()

    for address in email_addresses:
        if address.get("email_address"):
            return str(address["email_address"]).strip()

    return None
