"""Test setup.

The API tests run against a real PostgreSQL database, not mocks. To avoid
wiping your demo data, they use a SEPARATE database named "<DB_NAME>_test",
which is created (if missing) and rebuilt from db/schema.sql on every run.
"""

import os
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from app import db  # also loads .env

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


@pytest.fixture(scope="session", autouse=True)
def test_database():
    main_db = os.environ["DB_NAME"]
    test_db = os.environ.get("TEST_DB_NAME", f"{main_db}_test")

    # Create the test database if it does not exist yet.
    with psycopg.connect(db.conninfo(), autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (test_db,)
        ).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{test_db}"')

    # Point the app at the test database for the rest of the run.
    os.environ["DB_NAME"] = test_db

    # Rebuild the tables from scratch using the real schema file.
    with psycopg.connect(db.conninfo()) as conn:
        conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
        conn.execute(SCHEMA_FILE.read_text())

    yield test_db
    os.environ["DB_NAME"] = main_db


@pytest.fixture
def data():
    """Empty the tables and insert a small, known set of rows for each test."""
    with db.get_connection() as conn:
        conn.execute("TRUNCATE transfers, recipients, customers RESTART IDENTITY CASCADE")
        alice = conn.execute(
            """INSERT INTO customers (full_name, email, phone, national_id, address)
               VALUES ('Test Alice', 'alice@example.com', '+263770000101', 'TEST-0001', '1 Test Rd')
               RETURNING id"""
        ).fetchone()["id"]
        bob = conn.execute(
            """INSERT INTO customers (full_name, email, phone, national_id, address)
               VALUES ('Test Bob', 'bob@example.com', '+263770000102', 'TEST-0002', '2 Test Rd')
               RETURNING id"""
        ).fetchone()["id"]
        alice_recipient = conn.execute(
            "INSERT INTO recipients (customer_id, full_name, phone) "
            "VALUES (%s, 'Alice Recipient', '+263780000101') RETURNING id",
            (alice,),
        ).fetchone()["id"]
        bob_recipient = conn.execute(
            "INSERT INTO recipients (customer_id, full_name, phone) "
            "VALUES (%s, 'Bob Recipient', '+263780000102') RETURNING id",
            (bob,),
        ).fetchone()["id"]
    return {
        "alice": alice,
        "bob": bob,
        "alice_recipient": alice_recipient,
        "bob_recipient": bob_recipient,
    }


@pytest.fixture
def client():
    from app.main import app

    return TestClient(app)
