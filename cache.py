# cache.py
import os
import json
import asyncio
import secrets
from typing import Optional, Callable, Any
import aiosqlite
import redis.asyncio as aioredis

DB_PATH = os.getenv("SQLITE_DB_PATH", "./database.db")
REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD") or None
CACHE_TTL = int(os.getenv("CACHE_TTL_SECONDS", "300"))
LOCK_TTL_MS = int(os.getenv("LOCK_TTL_MS", "5000"))

# create a single redis client (async)
redis = aioredis.Redis(host=REDIS_HOST, port=REDIS_PORT, password=REDIS_PASSWORD, decode_responses=True)

def key_for_user(user_id: str) -> str:
    return f"app:user:{user_id}"

async def safe_get(key: str) -> Optional[dict]:
    try:
        raw = await redis.get(key)
        if raw is None:
            return None
        return json.loads(raw)
    except Exception as e:
        # log and fallback to DB
        print("Redis get error:", e)
        return None

async def safe_set(key: str, value: Any, ttl: int = CACHE_TTL):
    try:
        await redis.set(key, json.dumps(value), ex=ttl)
    except Exception as e:
        print("Redis set error (best-effort):", e)

async def safe_del(key: str):
    try:
        await redis.delete(key)
    except Exception as e:
        print("Redis del error (best-effort):", e)

# Lock helpers using SET NX PX and safe release via Lua
async def acquire_lock(lock_key: str, lock_val: str, ttl_ms: int = LOCK_TTL_MS) -> bool:
    try:
        # redis.set returns True if set
        return await redis.set(lock_key, lock_val, nx=True, px=ttl_ms)
    except Exception as e:
        print("Redis acquire lock error:", e)
        return False

_RELEASE_LUA = """
if redis.call("get", KEYS[1]) == ARGV[1] then
  return redis.call("del", KEYS[1])
else
  return 0
end
"""

async def release_lock(lock_key: str, lock_val: str):
    try:
        await redis.eval(_RELEASE_LUA, 1, lock_key, lock_val)
    except Exception as e:
        print("Redis release lock error:", e)

# DB access (SQLite)
async def fetch_user_from_db(user_id: str) -> Optional[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,))
        row = await cur.fetchone()
        await cur.close()
        if row:
            return dict(row)
        return None

# Cache-aside read with stampede protection
async def get_user_with_cache(user_id: str, db_fetch_fn: Optional[Callable[[], Any]] = None):
    """
    db_fetch_fn: optional async callable returning user dict or None.
    If not provided, uses built-in SQLite fetch.
    Returns: {"from_cache": bool, "value": dict | None}
    """
    if db_fetch_fn is None:
        db_fetch_fn = lambda: fetch_user_from_db(user_id)

    cache_key = key_for_user(user_id)

    # 1) try cache
    cached = await safe_get(cache_key)
    if cached is not None:
        return {"from_cache": True, "value": cached}

    # 2) cache miss -> try acquire lock
    lock_key = cache_key + ":lock"
    lock_val = secrets.token_hex(8)
    got_lock = await acquire_lock(lock_key, lock_val)

    if not got_lock:
        # someone else is populating; short wait then retry
        await asyncio.sleep(0.06)
        retry = await safe_get(cache_key)
        if retry is not None:
            return {"from_cache": True, "value": retry}

    try:
        # double-check in case we won race
        again = await safe_get(cache_key)
        if again is not None:
            return {"from_cache": True, "value": again}

        # fetch from DB (async)
        user = await db_fetch_fn()
        if user is not None:
            await safe_set(cache_key, user)
        return {"from_cache": False, "value": user}
    finally:
        if got_lock:
            await release_lock(lock_key, lock_val)
