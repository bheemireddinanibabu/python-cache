# db_init.py
import asyncio
import os
import aiosqlite

DB_PATH = os.getenv("SQLITE_DB_PATH", "./database.db")

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL
);
"""

SEED_SQL = """
INSERT OR IGNORE INTO users (id, name, email)
VALUES (1, 'Nani Example', 'nani@example.com');
"""

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        # Use WAL for better concurrency
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute(CREATE_SQL)
        await db.execute(SEED_SQL)
        await db.commit()
    print("Initialized SQLite DB at", DB_PATH)

if __name__ == "__main__":
    asyncio.run(init_db())
