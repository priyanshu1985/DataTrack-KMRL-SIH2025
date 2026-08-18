"""
Supabase client for server-side operations.

⚠️ CRITICAL SECURITY ARCHITECTURE:
=================================

This module is the ONLY place where Supabase clients should be instantiated
in the backend. This ensures proper key management and RLS policy enforcement.

CLIENT TYPES:
-------------
1. Admin Client (SERVICE_ROLE_KEY):
   - Bypasses Row Level Security (RLS)
   - Used for ALL server-side database writes
   - MUST be used in backend services (DocumentService, etc.)
   - NEVER expose to frontend/browser

2. Anonymous Client (ANON_KEY):
   - Respects Row Level Security (RLS) policies
   - Used for frontend client operations
   - Safe to expose to browser
   - NOT used in backend services

USAGE RULES:
------------
✅ DO:
   - Import get_supabase_admin() in backend services
   - Use SERVICE_ROLE_KEY only in backend/.env (never frontend)
   - Centralize all client creation through this module

❌ DON'T:
   - Never call create_client() directly in services
   - Never expose SERVICE_ROLE_KEY to frontend
   - Never use ANON_KEY for server-side writes
   - Never bypass this centralized client module

SECURITY IMPLICATIONS:
---------------------
- SERVICE_ROLE_KEY has full database access (bypasses RLS)
- If exposed to frontend, attackers can read/write/delete ALL data
- Frontend MUST only use ANON_KEY (controlled by RLS policies)
- All server writes MUST use get_supabase_admin() from this module

For client-side operations (frontend), use the public anon key with RLS.
"""

import logging
from typing import Optional, Dict, Any, List
from supabase import create_client, Client
from ..config.settings import get_settings

logger = logging.getLogger(__name__)

# Global client instances (singletons)
_supabase_admin: Optional[Client] = None
_supabase_anon: Optional[Client] = None


def get_supabase_admin() -> Client:
    """
    Get Supabase admin client using service role key.

    WARNING: This client bypasses Row Level Security (RLS).
    Use only in server-side code for administrative operations.

    Returns:
        Client: Supabase client with service role privileges

    Raises:
        ValueError: If Supabase configuration is missing
        Exception: If client initialization fails
    """
    global _supabase_admin

    if _supabase_admin is None:
        settings = get_settings()

        # Validate configuration
        if not settings.SUPABASE_URL:
            raise ValueError("SUPABASE_URL environment variable is required")
        if not settings.SUPABASE_SERVICE_ROLE_KEY:
            raise ValueError("SUPABASE_SERVICE_ROLE_KEY environment variable is required")

        try:
            _supabase_admin = create_client(
                settings.SUPABASE_URL,
                settings.SUPABASE_SERVICE_ROLE_KEY
            )

            # Test the connection with a simple query
            _test_connection(_supabase_admin)

            logger.info("✅ Supabase admin client initialized successfully")

        except Exception as e:
            logger.error(f"❌ Failed to initialize Supabase admin client: {e}")
            raise Exception(f"Supabase initialization failed: {e}")

    return _supabase_admin


def get_supabase_anon() -> Client:
    """
    Get Supabase anonymous client using public anon key.

    This client respects Row Level Security (RLS) policies.
    Use for operations that should be limited by RLS.

    Returns:
        Client: Supabase client with anonymous privileges
    """
    global _supabase_anon

    if _supabase_anon is None:
        settings = get_settings()

        # Validate anon key is configured
        if not settings.SUPABASE_ANON_KEY:
            raise ValueError("SUPABASE_ANON_KEY environment variable is required")
        if not settings.SUPABASE_URL:
            raise ValueError("SUPABASE_URL environment variable is required")

        try:
            _supabase_anon = create_client(
                settings.SUPABASE_URL,
                settings.SUPABASE_ANON_KEY
            )
            logger.info("✅ Supabase anonymous client initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Supabase anonymous client: {e}")
            raise Exception(f"Supabase anonymous client initialization failed: {e}")

    return _supabase_anon


def _test_connection(client: Client) -> bool:
    """
    Test Supabase connection with a simple query.

    Args:
        client: Supabase client to test

    Returns:
        bool: True if connection successful

    Raises:
        Exception: If connection test fails
    """
    try:
        # Simple query to test connection
        # This should work even if the table doesn't exist - it will just return an error we can catch
        result = client.table('documents').select('id').limit(1).execute()
        logger.info("✅ Supabase connection test successful")
        return True
    except Exception as e:
        # Log the error but don't fail - the table might not exist yet during initial setup
        logger.warning(f"⚠️ Supabase connection test warning (may be normal during setup): {e}")
        return False


def check_supabase_health() -> Dict[str, Any]:
    """
    Check Supabase service health and configuration.

    Returns:
        Dict with health status information
    """
    try:
        settings = get_settings()

        # Check configuration
        config_status = {
            "url_configured": bool(settings.SUPABASE_URL),
            "service_key_configured": bool(settings.SUPABASE_SERVICE_ROLE_KEY)
        }

        if not all(config_status.values()):
            return {
                "status": "unhealthy",
                "config": config_status,
                "error": "Missing Supabase configuration"
            }

        # Test client initialization
        try:
            client = get_supabase_admin()
            connection_ok = _test_connection(client)

            return {
                "status": "healthy" if connection_ok else "degraded",
                "config": config_status,
                "connection": connection_ok,
                "url": settings.SUPABASE_URL.split('@')[1] if settings.SUPABASE_URL and '@' in settings.SUPABASE_URL else "configured"
            }

        except Exception as e:
            return {
                "status": "unhealthy",
                "config": config_status,
                "connection": False,
                "error": str(e)
            }

    except Exception as e:
        return {
            "status": "unhealthy",
            "error": f"Health check failed: {e}"
        }
