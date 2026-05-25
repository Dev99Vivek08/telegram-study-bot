"""
Admin password session manager.
Tracks verified admin sessions with TTL and failed attempt lockouts.
"""
import time
from utils.logger import get_logger
import config

log = get_logger(__name__)

_verified_sessions: dict[int, float] = {}
_failed_attempts: dict[int, list[float]] = {}
_lockouts: dict[int, float] = {}


def is_session_valid(user_id: int) -> bool:
    if user_id not in _verified_sessions:
        return False
    expiry = _verified_sessions[user_id]
    if time.time() > expiry:
        del _verified_sessions[user_id]
        log.info(f"Admin session expired for user {user_id}")
        return False
    return True


def create_session(user_id: int):
    expiry = time.time() + config.ADMIN_SESSION_MINUTES * 60
    _verified_sessions[user_id] = expiry
    _failed_attempts.pop(user_id, None)
    log.info(f"Admin session created for user {user_id} (expires in {config.ADMIN_SESSION_MINUTES}m)")


def revoke_session(user_id: int):
    _verified_sessions.pop(user_id, None)
    log.info(f"Admin session revoked for user {user_id}")


def session_remaining_minutes(user_id: int) -> int:
    if user_id not in _verified_sessions:
        return 0
    remaining = _verified_sessions[user_id] - time.time()
    return max(0, int(remaining // 60))


def is_locked_out(user_id: int) -> tuple[bool, int]:
    if user_id not in _lockouts:
        return False, 0
    unlock_at = _lockouts[user_id]
    remaining = int(unlock_at - time.time())
    if remaining <= 0:
        del _lockouts[user_id]
        _failed_attempts.pop(user_id, None)
        return False, 0
    return True, remaining


def record_failed_attempt(user_id: int) -> tuple[int, bool]:
    now = time.time()
    window = config.ADMIN_LOCKOUT_MINUTES * 60
    attempts = _failed_attempts.get(user_id, [])
    attempts = [t for t in attempts if now - t < window]
    attempts.append(now)
    _failed_attempts[user_id] = attempts
    count = len(attempts)
    locked = False
    if count >= config.ADMIN_MAX_ATTEMPTS:
        _lockouts[user_id] = now + config.ADMIN_LOCKOUT_MINUTES * 60
        _failed_attempts.pop(user_id, None)
        locked = True
        log.warning(f"Admin {user_id} locked out after {count} failed attempts")
    return count, locked


def verify_password(user_id: int, password: str) -> bool:
    return password.strip() == config.ADMIN_PASSWORD.strip()
