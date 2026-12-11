
import json
import os
import redis
from redis.backoff import NoBackoff
from redis.retry import Retry


redis_client = redis.Redis.from_url(
    os.getenv("REDIS_URL", "redis://localhost:6379/1"),
    decode_responses=True,
    socket_connect_timeout=0.25,
    socket_timeout=0.25,
    retry=Retry(NoBackoff(), 0)
)


def get_cache(key):
    try:
        cached_data = redis_client.get(key)

        if cached_data:
            return json.loads(cached_data)

    except redis.RedisError as error:
        print(f"Redis cache read error: {error}")

    return None


def set_cache(key, data, timeout=300):
    try:
        redis_client.setex(
            key,
            timeout,
            json.dumps(data, default=str)
        )

    except redis.RedisError as error:
        print(f"Redis cache write error: {error}")


def delete_cache(key):
    try:
        redis_client.delete(key)

    except redis.RedisError as error:
        print(f"Redis cache delete error: {error}")


def clear_cache_pattern(pattern):
    try:
        keys = redis_client.scan_iter(match=pattern)

        for key in keys:
            redis_client.delete(key)

    except redis.RedisError as error:
        print(f"Redis cache clear error: {error}")
