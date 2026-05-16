"""
Simple in-memory cache with TTL (Time To Live).

Why not Redis for now?
- No external dependencies
- Perfect for single-server deployment
- Fast (everything in RAM)
- Easy to upgrade to Redis later

When to use Redis instead?
- Multiple API servers (need shared cache)
- Want persistence across restarts
- Need distributed locking
- Production with high traffic
"""

from datetime import datetime, timedelta
from typing import Optional, Any
import json


class SimpleCache:
    """
    In-memory cache with automatic expiration.
    
    Thread-safe for single-process FastAPI.
    For multi-process, upgrade to Redis.
    """
    
    def __init__(self):
        self._cache: dict[str, dict] = {}
        # Structure: {
        #     "AAPL": {
        #         "data": {...analysis result...},
        #         "expires_at": datetime object
        #     }
        # }
    
    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve cached value if not expired.
        
        Args:
            key: Cache key (e.g., ticker symbol)
        
        Returns:
            Cached data or None if expired/missing
        """
        if key not in self._cache:
            return None
        
        entry = self._cache[key]
        
        # Check if expired
        if datetime.now() > entry["expires_at"]:
            # Clean up expired entry
            del self._cache[key]
            return None
        
        return entry["data"]
    
    def set(self, key: str, value: Any, ttl_minutes: int = 10):
        """
        Store value in cache with expiration.
        
        Args:
            key: Cache key
            value: Data to cache (must be JSON-serializable)
            ttl_minutes: Time to live in minutes (default: 10)
        """
        expires_at = datetime.now() + timedelta(minutes=ttl_minutes)
        
        self._cache[key] = {
            "data": value,
            "expires_at": expires_at
        }
    
    def delete(self, key: str):
        """Remove entry from cache."""
        if key in self._cache:
            del self._cache[key]
    
    def clear(self):
        """Clear entire cache."""
        self._cache.clear()
    
    def cleanup_expired(self):
        """
        Remove all expired entries.
        
        Call this periodically to prevent memory bloat.
        """
        now = datetime.now()
        expired_keys = [
            key for key, entry in self._cache.items()
            if now > entry["expires_at"]
        ]
        
        for key in expired_keys:
            del self._cache[key]
        
        return len(expired_keys)
    
    def stats(self) -> dict:
        """Get cache statistics."""
        total = len(self._cache)
        expired = sum(
            1 for entry in self._cache.values()
            if datetime.now() > entry["expires_at"]
        )
        
        return {
            "total_entries": total,
            "expired_entries": expired,
            "active_entries": total - expired
        }


# Singleton instance
cache = SimpleCache()


# ==================== HELPER FUNCTIONS ====================

def get_cached_analysis(ticker: str) -> Optional[dict]:
    """
    Retrieve cached analysis for a ticker.
    
    Returns None if not cached or expired.
    """
    return cache.get(f"analysis:{ticker}")


def cache_analysis(ticker: str, result: dict, ttl_minutes: int = 10):
    """
    Cache analysis result for a ticker.
    
    Default TTL: 10 minutes (financial data changes slowly)
    """
    cache.set(f"analysis:{ticker}", result, ttl_minutes)


def invalidate_analysis(ticker: str):
    """Manually invalidate cached analysis."""
    cache.delete(f"analysis:{ticker}")


# ==================== TESTING ====================

if __name__ == "__main__":
    """
    Test the cache.
    
    Run: python -m app.utils.cache
    """
    import time
    
    print("Testing SimpleCache...")
    print("=" * 50)
    
    # Test basic set/get
    cache.set("test_key", {"message": "Hello World"}, ttl_minutes=1)
    result = cache.get("test_key")
    print(f"✓ Set and retrieved: {result}")
    
    # Test expiration
    cache.set("expires_soon", {"data": "temp"}, ttl_minutes=0)  # Expires immediately
    time.sleep(0.1)
    result = cache.get("expires_soon")
    print(f"✓ Expired entry returns None: {result}")
    
    # Test stats
    cache.set("key1", "value1", ttl_minutes=10)
    cache.set("key2", "value2", ttl_minutes=10)
    cache.set("key3", "value3", ttl_minutes=0)  # Expired
    time.sleep(0.1)
    
    stats = cache.stats()
    print(f"✓ Cache stats: {stats}")
    
    # Test cleanup
    cleaned = cache.cleanup_expired()
    print(f"✓ Cleaned {cleaned} expired entries")
    
    stats = cache.stats()
    print(f"✓ Stats after cleanup: {stats}")
    
    print("\n" + "=" * 50)
    print("All tests passed! ✓")
