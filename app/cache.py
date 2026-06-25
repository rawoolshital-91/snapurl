import redis
import os
from datetime import datetime, timedelta
import json

# Connect to Redis
redis_client = redis.StrictRedis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", 6379)),
    db=0,
    decode_responses=True,  # Returns strings, not bytes
)

# Cache configuration
CACHE_TTL = 86400  # 24 hours in seconds


def get_cached_url(short_code: str) -> str:
    """
    Retrieve a long URL from cache.

    Returns: long_url string, or None if not cached

    Why we use get() instead of exists() + get():
    - Single Redis call (faster)
    - Atomic (no race condition between check and get)
    """
    key = f"url:{short_code}"
    return redis_client.get(key)


def cache_url(short_code: str, long_url: str, ttl: int = CACHE_TTL):
    """
    Store a long URL in cache with TTL.

    Args:
    - short_code: e.g., "aB3xKz"
    - long_url: e.g., "https://example.com/dashboard"
    - ttl: time-to-live in seconds (default 24 hours)

    Redis command: SET key value EX ttl
    - SET: store the value
    - EX ttl: expire after ttl seconds
    """
    key = f"url:{short_code}"
    redis_client.setex(key, ttl, long_url)


def delete_cached_url(short_code: str):
    """
    Remove a URL from cache (if you ever need to invalidate).
    """
    key = f"url:{short_code}"
    redis_client.delete(key)


def cache_health_check():
    """
    Test Redis connection.
    """
    try:
        redis_client.ping()
        return True
    except Exception as e:
        print(f"Redis connection error: {e}")
        return False


# ==================== RATE LIMITING ====================

RATE_LIMIT_REQUESTS = 100
RATE_LIMIT_WINDOW = 60


def is_rate_limited(ip: str) -> bool:
    key = f"rate_limit:{ip}"

    # Increment request count
    current_count = redis_client.incr(key)

    # First request: set the expiry window
    if current_count == 1:
        redis_client.expire(key, RATE_LIMIT_WINDOW)

    # Check limit
    return current_count > RATE_LIMIT_REQUESTS


def get_rate_limit_remaining(ip: str) -> int:
    key = f"rate_limit:{ip}"

    current_count = redis_client.get(key)

    if current_count is None:
        return RATE_LIMIT_REQUESTS

    return max(0, RATE_LIMIT_REQUESTS - int(current_count))
