import json
import redis
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

class CacheService:
    def __init__(self):
        try:
            self.client = redis.Redis.from_url(REDIS_URL, socket_timeout=2)
            # Test connection
            self.client.ping()
            self.enabled = True
            print(f"Redis cache initialized successfully: {REDIS_URL}")
        except Exception as e:
            print(f"Redis connection failed: {e}. Falling back to in-memory cache.")
            self.client = {}
            self.enabled = False

    def get(self, key: str):
        if self.enabled:
            try:
                data = self.client.get(key)
                return json.loads(data) if data else None
            except Exception as e:
                print(f"Redis get error: {e}")
                return None
        else:
            return self.client.get(key)

    def set(self, key: str, value: dict, ttl: int = 3600):
        if self.enabled:
            try:
                self.client.setex(key, ttl, json.dumps(value))
            except Exception as e:
                print(f"Redis set error: {e}")
        else:
            self.client[key] = value

cache = CacheService()
