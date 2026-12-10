"""Database connection settings and helper.

All settings come from environment variables. For local runs they can live in
a .env file (copied from .env.example), which is never committed.
"""

import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()  # reads .env if it exists; real environment variables win


def conninfo() -> str:
    """Build the connection string from environment variables.
    Read on every call, so tests can change the variables at runtime."""
    return psycopg.conninfo.make_conninfo(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        connect_timeout=3,
    )


def get_connection() -> psycopg.Connection:
    """Open a connection whose rows come back as dicts, e.g. row["amount"].

    Used as `with get_connection() as conn:` - the block commits if it
    succeeds, rolls back if it raises, and always closes the connection.
    """
    return psycopg.connect(conninfo(), row_factory=dict_row)
