"""SafeCache must degrade to "no cache" instead of failing requests when Redis is down."""
import redis

from Backend.utils.redis_client import SafeCache


class FakeRedis:
    def __init__(self):
        self.store = {}
        self.down = False
        self.calls = 0

    def _check(self):
        self.calls += 1
        if self.down:
            raise redis.ConnectionError('down')

    def get(self, key):
        self._check()
        return self.store.get(key)

    def setex(self, key, seconds, value):
        self._check()
        self.store[key] = value

    def delete(self, *keys):
        self._check()
        for key in keys:
            self.store.pop(key, None)

    def ping(self):
        self._check()
        return True


def test_cache_round_trip():
    cache = SafeCache(FakeRedis())
    cache.setex('k', 60, 'v')
    assert cache.get('k') == 'v'
    cache.delete('k')
    assert cache.get('k') is None
    assert cache.ping() is True


def test_cache_outage_returns_none_and_backs_off():
    client = FakeRedis()
    client.down = True
    cache = SafeCache(client)
    assert cache.get('k') is None
    assert cache.ping() is False
    # After one failure Redis is skipped for RETRY_AFTER seconds instead of timing out per request.
    assert client.calls == 1
    cache.setex('k', 60, 'v')
    assert client.calls == 1


def test_cache_recovers_after_the_back_off(monkeypatch):
    client = FakeRedis()
    client.down = True
    cache = SafeCache(client)
    cache.get('k')
    client.down = False
    monkeypatch.setattr(cache, '_down_until', 0.0)
    cache.setex('k', 60, 'v')
    assert cache.get('k') == 'v'
