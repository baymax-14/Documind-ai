"""Authentication dependencies.

Development only: the user is taken from the X-User-Id header, unverified.
There is no real login yet, so production refuses every request.
"""

from typing import Optional
from uuid import UUID, uuid5, NAMESPACE_DNS
from fastapi import Header, HTTPException, status, Depends
from pydantic import BaseModel

from app.core.config import settings


class AuthenticatedUser(BaseModel):
    id: UUID
    auth_subject: str
    email: Optional[str] = None
    is_active: bool = True


async def get_current_user(
    x_user_id: Optional[str] = Header(None, description="Mock/Dev user subject header"),
) -> AuthenticatedUser:
    """Returns the dev user named by X-User-Id, or a stable demo user."""
    # The header is not verified: anyone could claim any user, so fail closed.
    if settings.ENVIRONMENT == "production":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication is not configured for production.",
        )
    subject = x_user_id or "demo-user-sub-12345"
    
    # Generate deterministic UUID from subject string for stable dev testing
    user_id = uuid5(NAMESPACE_DNS, subject)
    
    return AuthenticatedUser(
        id=user_id,
        auth_subject=subject,
        email=f"{subject}@documind.local",
        is_active=True,
    )


async def get_current_user_id(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UUID:
    """Extracts user UUID directly from the authenticated user context."""
    return current_user.id

