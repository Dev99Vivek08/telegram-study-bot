import time
from cachetools import TTLCache, LRUCache
from functools import wraps
from config import CACHE_TTL, CACHE_MAX_SIZE

materials_cache = TTLCache(maxsize=CACHE_MAX_SIZE, ttl=CACHE_TTL)
users_cache = TTLCache(maxsize=CACHE_MAX_SIZE, ttl=CACHE_TTL)
stats_cache = TTLCache(maxsize=50, ttl=60)
search_cache = TTLCache(maxsize=200, ttl=120)

_spam_tracker: dict[int, list[float]] = {}
_banned_users: dict[int, float] = {}


def track_spam(user_id: int, window: int, max_messages: int, ban_duration: int) -> bool:
    now = time.time()

    if user_id in _banned_users:
        if now < _banned_users[user_id]:
            return True
        else:
            del _banned_users[user_id]

    if user_id not in _spam_tracker:
        _spam_tracker[user_id] = []

    _spam_tracker[user_id] = [t for t in _spam_tracker[user_id] if now - t < window]
    _spam_tracker[user_id].append(now)

    if len(_spam_tracker[user_id]) > max_messages:
        _banned_users[user_id] = now + ban_duration
        _spam_tracker.pop(user_id, None)
        return True

    return False


def is_banned(user_id: int) -> bool:
    now = time.time()
    if user_id in _banned_users:
        if now < _banned_users[user_id]:
            return True
        del _banned_users[user_id]
    return False


def get_ban_remaining(user_id: int) -> int:
    now = time.time()
    if user_id in _banned_users:
        remaining = _banned_users[user_id] - now
        return max(0, int(remaining))
    return 0


def invalidate_materials_cache():
    materials_cache.clear()


def invalidate_users_cache():
    users_cache.clear()
