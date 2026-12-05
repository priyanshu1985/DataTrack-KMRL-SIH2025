"""
Authentication router for DataTrack backend (updated).
- Uses local JWKS verification (cached public keys) as primary stateless path.
- Caches verified Supabase tokens in a bounded short-TTL in-memory cache to
  eliminate per-request network round-trips to Supabase Auth.
- Keeps a simple "demo" token fallback for hackathon/demo use:
    Authorization: Bearer demo:{user_id}:{role}
- Exposes get_current_user dependency for use across routers.
- Provides /auth/me, /auth/validate and /auth/health endpoints.
"""
import asyncio
import hashlib
import logging
import threading
import time
from collections import OrderedDict
from typing import Optional, Dict, Any

import jwt
from jwt import PyJWKClient
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from ..config.settings import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()


def _extract_role(user_data: Dict[str, Any], default: str = "viewer") -> str:
    """Extract role uniformly from validated user claims or metadata."""
    return (
        user_data.get("role")
        or (user_data.get("app_metadata") or {}).get("role")
        or (user_data.get("user_metadata") or {}).get("role")
        or default
    )


class _TokenTTLCache:
    """Thread-safe bounded LRU + TTL cache for verified JWT user payloads."""

    def __init__(self, max_size: int = 1024, max_ttl_seconds: int = 120):
        self._max_size = max_size
        self._max_ttl = max_ttl_seconds
        self._entries: OrderedDict[str, tuple[float, Dict[str, Any]]] = OrderedDict()
        self._lock = threading.Lock()

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def get(self, token: str) -> Optional[Dict[str, Any]]:
        key = self._hash_token(token)
        now = time.time()
        with self._lock:
            item = self._entries.get(key)
            if not item:
                return None
            expires_at, payload = item
            if now >= expires_at:
                del self._entries[key]
                return None
            self._entries.move_to_end(key)
            return dict(payload)

    def set(self, token: str, payload: Dict[str, Any], token_exp: Optional[float] = None) -> None:
        now = time.time()
        ttl = self._max_ttl
        if token_exp is not None:
            remaining = token_exp - now
            if remaining <= 0:
                return
            ttl = min(self._max_ttl, remaining)

        key = self._hash_token(token)
        with self._lock:
            self._entries[key] = (now + ttl, dict(payload))
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_size:
                self._entries.popitem(last=False)


# -------------------------
# Supabase JWT validator
# -------------------------
class SupabaseJWTValidator:
    def __init__(self):
        self.settings = get_settings()
        self._token_cache = _TokenTTLCache(max_size=1024, max_ttl_seconds=120)
        self._jwk_client: Optional[PyJWKClient] = None
        self._jwks_url: Optional[str] = None
        self._jwk_lock = threading.Lock()

    def _get_jwk_client(self) -> Optional[PyJWKClient]:
        supabase_url = (self.settings.SUPABASE_URL or "").strip().rstrip("/")
        if not supabase_url:
            return None
        jwks_url = f"{supabase_url}/auth/v1/.well-known/jwks.json"
        with self._jwk_lock:
            if self._jwk_client is None or self._jwks_url != jwks_url:
                self._jwks_url = jwks_url
                self._jwk_client = PyJWKClient(
                    jwks_url,
                    cache_keys=True,
                    max_cached_keys=16,
                    lifespan=3600,
                    timeout=5,
                )
            return self._jwk_client

    @staticmethod
    def _build_user_dict(payload: Dict[str, Any], auth_method: str) -> Dict[str, Any]:
        sub = payload.get("sub")
        app_meta = payload.get("app_metadata") or {}
        user_meta = payload.get("user_metadata") or {}
        role = user_meta.get("role") or app_meta.get("role") or payload.get("role") or "viewer"
        # Supabase sets top-level role="authenticated" for logged-in users; prefer metadata role when present
        if role == "authenticated":
            role = user_meta.get("role") or app_meta.get("role") or "viewer"
        return {
            "id": sub,
            "email": payload.get("email"),
            "role": role,
            "sub": sub,
            "app_metadata": app_meta,
            "user_metadata": user_meta,
            "auth_method": auth_method,
        }

    def _verify_via_jwks(self, token: str) -> Optional[Dict[str, Any]]:
        client = self._get_jwk_client()
        if not client:
            return None

        signing_key = client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256", "ES256"],
            options={"verify_aud": False, "verify_exp": True},
        )
        if not payload.get("sub"):
            raise HTTPException(status_code=401, detail="Invalid token payload: missing sub")
        return payload

    async def validate_token(self, token: str) -> Dict[str, Any]:
        """Validate JWT token using local cache, JWKS verification, or Supabase Auth fallback."""
        cached = self._token_cache.get(token)
        if cached is not None:
            return cached

        # Peek expiration early without trusting signature so expired tokens fail fast
        token_exp: Optional[float] = None
        token_alg: Optional[str] = None
        try:
            header = jwt.get_unverified_header(token)
            token_alg = header.get("alg")
            unverified = jwt.decode(token, options={"verify_signature": False, "verify_exp": True})
            token_exp = unverified.get("exp")
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except jwt.InvalidTokenError as e:
            logger.warning(f"Malformed JWT header/payload: {e}")
            raise HTTPException(status_code=401, detail="Invalid token")

        # 1. Fast stateless verification via cached JWKS (RS256 / ES256)
        if token_alg in ("RS256", "ES256"):
            try:
                payload = await asyncio.to_thread(self._verify_via_jwks, token)
                if payload:
                    user_dict = self._build_user_dict(payload, "supabase_jwks")
                    self._token_cache.set(token, user_dict, token_exp)
                    return user_dict
            except jwt.ExpiredSignatureError:
                raise HTTPException(status_code=401, detail="Token has expired")
            except HTTPException:
                raise
            except Exception as e:
                logger.debug(f"JWKS verification fallback triggered ({token_alg}): {e}")

        # 2. Fallback for HS256 / JWKS miss: verify via Supabase Auth API once and cache result
        try:
            from ..clients.supabase_client import get_supabase_admin
            admin = get_supabase_admin()
            if admin:
                user_res = await asyncio.to_thread(admin.auth.get_user, token)
                if user_res and user_res.user:
                    u = user_res.user
                    app_meta = u.app_metadata or {}
                    user_meta = u.user_metadata or {}
                    role = user_meta.get("role") or app_meta.get("role") or "viewer"
                    user_dict = {
                        "id": u.id,
                        "email": u.email,
                        "role": role,
                        "sub": u.id,
                        "app_metadata": app_meta,
                        "user_metadata": user_meta,
                        "auth_method": "supabase_jwt",
                    }
                    self._token_cache.set(token, user_dict, token_exp)
                    return user_dict
        except Exception as e:
            logger.warning(f"Supabase auth get_user verification failed: {e}")
            if self.settings.SUPABASE_URL:
                raise HTTPException(status_code=401, detail="Invalid or expired authentication token")

        # 3. Local-only fallback when Supabase is unconfigured
        if not self.settings.SUPABASE_URL:
            sub = unverified.get("sub")
            if not sub:
                raise HTTPException(status_code=401, detail="Invalid token payload: missing sub")
            user_dict = self._build_user_dict(unverified, "jwt_claims")
            self._token_cache.set(token, user_dict, token_exp)
            return user_dict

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
        return {"id": parts[1], "role": parts[2], "email": f"{parts[1]}@example.local", "auth_method": "demo"}
    raise HTTPException(status_code=401, detail="Invalid demo token format")

# -------------------------
# Dependency: get_current_user
# Accepts either a Supabase JWT or the demo token fallback.
# -------------------------
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    token = credentials.credentials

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
        role = _extract_role(current_user, default="user")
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
        role = _extract_role(current_user, default="user")

        return {
            "success": True,
            "data": {
                "id": current_user.get("id"),
                "email": current_user.get("email"),
                "role": role,
                "auth_method": current_user.get("auth_method")
            },
            "message": "User information retrieved"
        }
    except Exception:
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
    """Lightweight auth health check (verifies JWKS endpoint availability when configured)."""
    try:
        settings = get_settings()
        jwks_ready = False
        if settings.SUPABASE_URL:
            client = jwt_validator._get_jwk_client()
            if client is not None:
                keys = await asyncio.to_thread(client.get_signing_keys)
                jwks_ready = bool(keys)

        return {"success": True, "data": {"status": "healthy", "jwks_cached": jwks_ready}, "message": "Auth healthy"}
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