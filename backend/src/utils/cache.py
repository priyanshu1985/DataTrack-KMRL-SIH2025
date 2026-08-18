"""
In-Memory Cache Service.
Provides caching for AI responses to reduce API calls and latency.
"""

import json
import hashlib
import logging
import time
from typing import Optional, Any, Dict
from functools import lru_cache

from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class CacheService:
    """
    Simple in-memory cache service.

    Features:
    - In-memory storage
    - Automatic serialization
    - TTL support
    - Hash-based keys
    """

    _instance: Optional['CacheService'] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.settings = get_settings()
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._enabled = self.settings.CACHE_ENABLED
        self._default_ttl = self.settings.CACHE_TTL
        self._initialized = True
        logger.info("In-memory cache initialized")

    def _is_expired(self, item: Dict[str, Any]) -> bool:
        """Check if cache item is expired."""
        if 'expires_at' not in item:
            return False
        return time.time() > item['expires_at']

    def _cleanup_expired(self):
        """Remove expired items from cache."""
        current_time = time.time()
        expired_keys = [
            key for key, item in self._cache.items()
            if 'expires_at' in item and current_time > item['expires_at']
        ]
        for key in expired_keys:
            del self._cache[key]

    def _generate_key(self, prefix: str, data: Any) -> str:
        """Generate hash-based cache key."""
        if isinstance(data, dict):
            # Sort dict keys for consistent hashing
            data_str = json.dumps(data, sort_keys=True)
        else:
            data_str = str(data)
        
        hash_obj = hashlib.sha256(data_str.encode())
        return f"{prefix}:{hash_obj.hexdigest()[:16]}"

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if not self._enabled:
            return None

        self._cleanup_expired()
        
        if key not in self._cache:
            return None
        
        item = self._cache[key]
        if self._is_expired(item):
            del self._cache[key]
            return None
        
        return item.get('value')

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL."""
        if not self._enabled:
            return False

        expires_at = None
        if ttl or self._default_ttl:
            expires_at = time.time() + (ttl or self._default_ttl)

        self._cache[key] = {
            'value': value,
            'expires_at': expires_at
        }
        
        # Cleanup periodically
        if len(self._cache) % 100 == 0:
            self._cleanup_expired()
        
        return True

    async def delete(self, key: str) -> bool:
        """Delete value from cache."""
        if not self._enabled:
            return False

        if key in self._cache:
            del self._cache[key]
            return True
        return False

    async def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        if not self._enabled:
            return False

        if key not in self._cache:
            return False
        
        item = self._cache[key]
        if self._is_expired(item):
            del self._cache[key]
            return False
        
        return True

    async def clear(self) -> bool:
        """Clear all cache entries."""
        if not self._enabled:
            return False

        self._cache.clear()
        return True

    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        self._cleanup_expired()
        return {
            'enabled': self._enabled,
            'total_keys': len(self._cache),
            'type': 'memory'
        }

    # Convenience methods for common operations
    async def get_classification(self, text: str) -> Optional[Dict[str, Any]]:
        """Get cached classification result."""
        key = self._generate_key("classify", {"text": text})
        return await self.get(key)

    async def set_classification(self, text: str, result: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Cache classification result."""
        key = self._generate_key("classify", {"text": text})
        return await self.set(key, result, ttl)

    async def get_extraction(self, text: str, entity_types: list) -> Optional[Dict[str, Any]]:
        """Get cached extraction result."""
        key = self._generate_key("extract", {"text": text, "entity_types": entity_types})
        return await self.get(key)

    async def set_extraction(self, text: str, entity_types: list, result: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Cache extraction result."""
        key = self._generate_key("extract", {"text": text, "entity_types": entity_types})
        return await self.set(key, result, ttl)

    async def get_embeddings(self, texts: list, model: str) -> Optional[Dict[str, Any]]:
        """Get cached embeddings."""
        key = self._generate_key("embed", {"texts": texts, "model": model})
        return await self.get(key)

    async def set_embeddings(self, texts: list, model: str, embeddings: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Cache embeddings."""
        key = self._generate_key("embed", {"texts": texts, "model": model})
        return await self.set(key, embeddings, ttl)


# In-memory fallback cache implementation
class MemoryCache:
    """Simple in-memory cache implementation."""
    
    def __init__(self):
        self._store: Dict[str, Any] = {}
        logger.info("Memory cache fallback initialized")

    async def get(self, key: str) -> Optional[Any]:
        return self._store.get(key)

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        self._store[key] = value
        return True

    async def delete(self, key: str) -> bool:
        if key in self._store:
            del self._store[key]
            return True
        return False

    async def exists(self, key: str) -> bool:
        return key in self._store

    async def clear(self) -> bool:
        self._store.clear()
        return True


@lru_cache()
def get_cache() -> CacheService:
    """Get cache service instance."""
    return CacheService()


# For backwards compatibility
async def test_cache_connection():
    """Test cache connection."""
    cache = get_cache()
    return await cache.get_stats()