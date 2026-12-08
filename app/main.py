import psycopg
from fastapi import FastAPI, HTTPException

from app.db import get_connection

app = FastAPI(title="Wiremit Transfers API")


@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
    except psycopg.OperationalError:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok"}