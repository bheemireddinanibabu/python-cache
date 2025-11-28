# Python Cache Application

A FastAPI-based web application demonstrating Redis caching with SQLite database integration.

## Features

- User management API with caching
- Redis-based caching with TTL
- Distributed locking mechanism
- SQLite database backend
- Error handling for cache failures

## Prerequisites

- Python 3.7+
- Redis server
- SQLite

## Installation

1. **Clone and setup virtual environment:**
```bash
cd c:\workspace\python-cache
python -m venv venv
venv\Scripts\activate
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Setup Redis:**
   - Download Redis for Windows from the `redis` folder
   - Start Redis server:
```bash
cd redis
redis-server.exe redis.windows.conf
```

4. **Initialize database:**
```bash
python db_init.py
```

5. **Configure environment (optional):**
Create `.env` file:
```
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
CACHE_TTL_SECONDS=300
LOCK_TTL_MS=5000
SQLITE_DB_PATH=./database.db
PORT=8000
```

## Usage

1. **Start the application:**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

2. **API Endpoints:**

- **GET /users/{user_id}** - Get user by ID (with caching)
- **PUT /users/{user_id}** - Update user (invalidates cache)

## Project Structure

```
python-cache/
├── main.py             # FastAPI application
├── cache.py            # Redis caching logic
├── db_init.py          # Database initialization
├── database.db         # SQLite database
├── requirements.txt    # Python dependencies
├── .env               # Environment variables
├── redis/             # Redis server files
└── venv/              # Virtual environment
```

## Dependencies

- fastapi==0.95.2
- uvicorn[standard]==0.22.0
- redis==5.0.1
- aiosqlite==0.18.0
- python-dotenv==1.0.0

## Cache Strategy

- **Cache-aside pattern** with distributed locking
- **TTL**: 300 seconds (configurable)
- **Lock TTL**: 5 seconds (configurable)
- Graceful fallback when Redis is unavailable

## Development

To run in development mode:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Interactive API Documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Troubleshooting

- **Redis connection errors**: Ensure Redis server is running
- **Import errors**: Activate virtual environment and install dependencies
- **Database errors**: Run `python db_init.py` to initialize database