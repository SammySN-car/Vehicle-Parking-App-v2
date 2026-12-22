import os
import time

import redis


class SafeCache:
    """Redis cache that degrades to "no cache" when Redis is not running.

    The summaries are cheap to recompute, so a missing Redis should slow them down,
    not turn them into 500 errors.
    """

    RETRY_AFTER = 30  # seconds to skip Redis after it failed once

    def __init__(self, client):
        self._client = client
        self._down_until = 0.0

    def _call(self, method, *args):
        if time.monotonic() < self._down_until:
            return None
        try:
            return getattr(self._client, method)(*args)
        except redis.RedisError:
            self._down_until = time.monotonic() + self.RETRY_AFTER
            return None

    def get(self, key):
        return self._call('get', key)

    def setex(self, key, seconds, value):
        self._call('setex', key, seconds, value)

    def delete(self, *keys):
        self._call('delete', *keys)

    def ping(self):
        return bool(self._call('ping'))


cache = SafeCache(redis.Redis.from_url(os.getenv('REDIS_CACHE_URL', 'redis://localhost:6379/2'),
                                      decode_responses=True,
                                      socket_connect_timeout=0.5, socket_timeout=0.5))

ADMIN_SUMMARY_KEY = 'admin_summary'


def user_summary_key(user_id):
    return f'user_summary:{user_id}'


def forget_summaries(user_id=None):
    """Drop cached summaries after a booking, release or lot change."""
    cache.delete(ADMIN_SUMMARY_KEY)
    if user_id is not None:
        cache.delete(user_summary_key(user_id))
