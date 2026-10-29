#!/bin/sh
set -e

echo "PETA-JKN Backend starting..."
echo "Waiting for MongoDB at ${MONGODB_URI:-mongodb://mongo:27017}..."

python - << 'EOF'
import os
import time
import sys
from pymongo import MongoClient

uri = os.getenv("MONGODB_URI", "mongodb://mongo:27017")
max_retries = 30
connected = False

for i in range(max_retries):
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=2000)
        client.server_info()
        print(f"[OK] MongoDB is responsive after {i+1} attempt(s).")
        connected = True
        break
    except Exception as e:
        print(f"[...] Waiting for MongoDB to become ready ({i+1}/{max_retries})...")
        time.sleep(1)

if not connected:
    print("[ERROR] Could not connect to MongoDB in time.", file=sys.stderr)
    sys.exit(1)
EOF

echo "Running idempotent database initialization & index verification..."
python -m app.init_db

echo "Starting FastAPI server via Uvicorn on 0.0.0.0:${PORT:-8009}..."
exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8009}
