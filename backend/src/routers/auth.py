"""
Authentication router for DataTrack backend (updated).
- Keeps Supabase JWT validation as primary method.
- Adds a simple "demo" token fallback for hackathon/demo use:
    Authorization: Bearer demo:{user_id}:{role}
  Example: "Bearer demo:alice:admin" or "Bearer demo:alice:user"
- Exposes get_current_user dependency for use across routers.
- Provides /auth/me, /auth/validate and /auth/health endpoints.
"""
import logging
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
import httpx
from datetime import datetime, timedelta
import time

from ..config.settings import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()

# -------------------------
# Supabase JWT validator
# -------------------------
class SupabaseJWTValidator:
    def __init__(self):
        self.settings = get_settings()

    async def validate_token(self, token: str) -> Dict[str, Any]:
        """Validate JWT token using Supabase Auth or token payload."""
        import asyncio
        from ..clients.supabase_client import get_supabase_admin

        # 1. Primary: Verify directly with Supabase Auth (supports ES256, RS256, HS256)
        try:
            admin = get_supabase_admin()
            if admin:
                def _fetch_user():
                    return admin.auth.get_user(token)
                user_res = await asyncio.to_thread(_fetch_user)
                if user_res and user_res.user:
                    u = user_res.user
                    role = (u.user_metadata or {}).get("role") or (u.app_metadata or {}).get("role") or "admin"
                    return {
                        "id": u.id,
                        "email": u.email,
                        "role": role,
                        "sub": u.id,
                        "auth_method": "supabase_jwt"
                    }
        except Exception as e:
            logger.warning(f"Supabase auth get_user verification failed: {e}")

        # 2. Fallback: Decode token payload directly
        try:
            payload = jwt.decode(
                token,
                options={"verify_signature": False, "verify_exp": True}
            )
            sub = payload.get("sub")
            if not sub:
                raise HTTPException(status_code=401, detail="Invalid token payload: missing sub")

            app_meta = payload.get("app_metadata", {})
            user_meta = payload.get("user_metadata", {})
            role = user_meta.get("role") or app_meta.get("role") or "viewer"

            return {
                "id": sub,
                "email": payload.get("email"),
                "role": role,
                "sub": sub,
                "auth_method": "jwt_claims"
            }
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except Exception as e:
            logger.warning(f"JWT decode failed: {e}")
            raise HTTPException(status_code=401, detail="Invalid token")

# single validator instance
jwt_validator = SupabaseJWTValidator()

# -------------------------
# Demo token parsing (safe fallback for hackathon)
# Format: "demo:{user_id}:{role}"
# e.g. Bearer demo:alice:admin
# -------------------------
def parse_demo_token(raw: str) -> Dict[str, str]:
    parts = raw.split(":")
    # expected "demo:{user_id}:{role}"
    if len(parts) == 3 and parts[0] == "demo":
        return {"id": parts[1], "role": parts[2], "email": f"{parts[1]}@example.local"}
    raise HTTPException(status_code=401, detail="Invalid demo token format")

# -------------------------
# Dependency: get_current_user
# Accepts either a Supabase JWT or the demo token fallback.
# -------------------------
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    token = credentials.credentials

    # Demo token fast-path
    # if token.startswith("demo:"):
    #     try:
    #         demo_info = parse_demo_token(token)
    #         return {
    #             "id": demo_info["id"],
    #             "email": demo_info.get("email"),
    #             "role": demo_info.get("role"),
    #             "auth_method": "demo"
    #         }
    #     except HTTPException:
    #         raise

    # Try demo token first (for testing)
    if token.startswith("demo:"):
        return parse_demo_token(token)

    # Otherwise validate as real JWT
    return await jwt_validator.validate_token(token)

# -------------------------
# Helper: require_role dependency factory
# -------------------------
def require_role(allowed_roles):
    async def _require(current_user: Dict = Depends(get_current_user)):
        role = None
        # role might live in different places based on token type
        if current_user.get("auth_method") == "demo":
            role = current_user.get("role")
        else:
            # try app_metadata or user_metadata
            role = (current_user.get("app_metadata") or {}).get("role") or (current_user.get("user_metadata") or {}).get("role")
        role = role or "user"
        if role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Forbidden: insufficient role")
        return current_user
    return _require

# -------------------------
# Public endpoints
# -------------------------
@router.get("/me")
async def get_user_info(current_user: Dict = Depends(get_current_user)):
    """Return basic user info from validated token."""
    try:
        # assemble safe user summary
        role = None
        if current_user.get("auth_method") == "demo":
            role = current_user.get("role")
        else:
            role = (current_user.get("app_metadata") or {}).get("role") or (current_user.get("user_metadata") or {}).get("role")

        return {
            "success": True,
            "data": {
                "id": current_user.get("id"),
                "email": current_user.get("email"),
                "role": role or "user",
                "auth_method": current_user.get("auth_method")
            },
            "message": "User information retrieved"
        }
    except Exception as e:
        logger.exception("Failed to return user info")
        raise HTTPException(status_code=500, detail="Failed to retrieve user information")

@router.post("/validate")
async def validate_token_endpoint(current_user: Dict = Depends(get_current_user)):
    """Simple token validation endpoint."""
    return {
        "success": True,
        "data": {"valid": True, "user_id": current_user.get("id"), "email": current_user.get("email")},
        "message": "Token valid"
    }

@router.get("/health")
async def auth_health_check():
    """Lightweight auth health check (attempts JWKS fetch but tolerates demo-only setups)."""
    try:
        # Try JWKS, but don't fail if Supabase isn't configured for a local demo setup
        settings = get_settings()
        if settings.SUPABASE_URL:
            await jwt_validator.get_jwks()
            jwks_cached = bool(jwt_validator.jwks_cache)
        else:
            jwks_cached = False

        return {"success": True, "data": {"status": "healthy", "jwks_cached": jwks_cached}, "message": "Auth healthy"}
    except Exception as e:
        logger.exception("Auth health check failed")
        return {"success": False, "data": {"status": "unhealthy", "error": str(e)}, "message": "Auth unhealthy"}


@router.post("/sse-token")
async def generate_sse_token(current_user: Dict = Depends(get_current_user)):
    """
    Generate short-lived token for SSE connections.
    Since EventSource cannot set Authorization headers, we need token in query param.
    """
    try:
        settings = get_settings()
        user_id = current_user.get("id")

        if not user_id:
            raise HTTPException(status_code=400, detail="User ID not found in token")

        # Create short-lived JWT for SSE
        payload = {
            "sub": user_id,
            "email": current_user.get("email"),
            "auth_method": current_user.get("auth_method"),
            "exp": int(time.time()) + settings.SSE_TOKEN_EXPIRY,
            "iat": int(time.time()),
            "purpose": "sse"
        }

        sse_token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

        logger.info(f"Generated SSE token for user {user_id}")

        return {
            "success": True,
            "data": {
                "token": sse_token,
                "expires_in": settings.SSE_TOKEN_EXPIRY,
                "user_id": user_id
            },
            "message": "SSE token generated"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to generate SSE token")
        raise HTTPException(status_code=500, detail="Failed to generate SSE token")