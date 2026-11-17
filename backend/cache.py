import json
import os

import redis

_client = redis.Redis.from_url(
    os.environ.get("EMP_REDIS_URL", "redis://localhost:6379") + "/2",
    decode_responses=True,
)

DEFAULT_TTL = 120  # seconds


def cache_get(key):
    try:
        raw = _client.get(key)
        return json.loads(raw) if raw else None
    except redis.RedisError:
        return None   # if Redis is down, the app still works (just slower)


def cache_set(key, value, ttl=DEFAULT_TTL):
    try:
        _client.setex(key, ttl, json.dumps(value))
    except redis.RedisError:
        pass


def cache_clear(prefix):
    """Delete every cached key that starts with `prefix`."""
    try:
        for k in _client.scan_iter(prefix + "*"):
            _client.delete(k)
    except redis.RedisError:
        pass