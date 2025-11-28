# main.py
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import asyncio

from dotenv import load_dotenv
load_dotenv()

from cache import get_user_with_cache, safe_set, safe_del, key_for_user, fetch_user_from_db
import aiosqlite

app = FastAPI(title="FastAPI SQLite + Redis Cache Demo")

DB_PATH = os.getenv("SQLITE_DB_PATH", "./database.db")

class UserUpdate(BaseModel):
    name: str | None = None
    email: str | None = None

# Helper: update sqlite record and return updated row (async)
async def update_user_in_db(user_id: str, name: str | None, email: str | None):
    if not name and not email:
        return None

    async with aiosqlite.connect(DB_PATH) as db:
        # Build dynamic update
        parts = []
        vals = []
        if name:
            parts.append("name = ?")
            vals.append(name)
        if email:
            parts.append("email = ?")
            vals.append(email)
        vals.append(user_id)
        set_clause = ", ".join(parts)
        sql = f"UPDATE users SET {set_clause} WHERE id = ?"
        await db.execute(sql, tuple(vals))
        await db.commit()
        cur = await db.execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,))
        row = await cur.fetchone()
        await cur.close()
        return dict(row) if row else None

@app.get("/users/{user_id}")
async def get_user(user_id: str):
    try:
        res = await get_user_with_cache(user_id)
        if res["value"] is None:
            # optional: also try DB (get_user_with_cache already did), but ensure 404
            raise HTTPException(status_code=404, detail="User not found")
        return {"from_cache": res["from_cache"], "user": res["value"]}
    except Exception as e:
        print("GET /users error:", e)
        raise HTTPException(status_code=500, detail="internal error")

@app.put("/users/{user_id}")
async def put_user(user_id: str, payload: UserUpdate):
    try:
        updated = await update_user_in_db(user_id, payload.name, payload.email)
        cache_key = key_for_user(user_id)
        if updated:
            await safe_set(cache_key, updated)
        else:
            await safe_del(cache_key)
        return {"updated": updated}
    except Exception as e:
        print("PUT /users error:", e)
        raise HTTPException(status_code=500, detail="internal error")

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=True)
