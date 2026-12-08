import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import get_connection
from app.main import app

DB_FOLDER = Path(__file__).parent.parent / "db"


@pytest.fixture(scope="session")
def client():
    """An API client that uses a fresh test database, not the real one."""
    with get_connection() as conn:
        conn.autocommit = True
        conn.execute("DROP DATABASE IF EXISTS wiremit_test")
        conn.execute("CREATE DATABASE wiremit_test")

    os.environ["DB_NAME"] = "wiremit_test"

    with get_connection() as conn:
        conn.execute((DB_FOLDER / "schema.sql").read_text(encoding="utf-8"))
        conn.execute((DB_FOLDER / "seed.sql").read_text(encoding="utf-8"))

    return TestClient(app)