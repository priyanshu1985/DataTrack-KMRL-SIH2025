"""
Authentication utilities for Supabase JWT tokens.
"""

import jwt
import logging
from typing import Optional
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from ..config.settings import get_settings

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)

class AuthUser:
    def __init__(self, user_id: str, email: str, role: str = "user"):
        self.id = user_id
        self.email = email
        self.role = role

async def verify_jwt_token(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Optional[AuthUser]:
    """
    Verify Supabase JWT token and return user information.
    Returns None if no token or invalid token (for optional auth).
    """
    if not credentials:
        return None

    try:
        settings = get_settings()

        # For demo purposes, we'll do a simple decode without verification
        # In production, you'd verify with Supabase's JWT secret
        token = credentials.credentials

        # Decode without verification for demo (NEVER do this in production!)
        payload = jwt.decode(token, options={"verify_signature": False})

        user_id = payload.get("sub")
        email = payload.get("email")
        role = payload.get("role", "user")

        if not user_id or not email:
            logger.warning("Invalid token payload")
            return None

        return AuthUser(user_id=user_id, email=email, role=role)

    except Exception as e:
        logger.warning(f"JWT token verification failed: {e}")
        return None

async def require_auth(user: Optional[AuthUser] = Depends(verify_jwt_token)) -> AuthUser:
    """
    Require authenticated user. Raises 401 if not authenticated.
    """
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user

async def optional_auth(user: Optional[AuthUser] = Depends(verify_jwt_token)) -> Optional[AuthUser]:
    """
    Optional authentication. Returns user if authenticated, None otherwise.
    """
    return user
