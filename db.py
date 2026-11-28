"""Database connection helpers (psycopg 3).

Connection settings come only from the DATABASE_URL environment variable.
There is no fallback: if it's missing, the app refuses to start.
"""
import os

import psycopg
from psycopg.rows import dict_row


def get_database_url():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Example:\n"
            "  export DATABASE_URL='postgresql://USER:PASSWORD@localhost:5432/w2_app'\n"
            "See README.md for setup steps."
        )
    return url


def connect():
    """Open a new connection. Rows come back as dicts.

    Use it as a context manager: `with connect() as conn:` commits when the
    block finishes, rolls back if it raises, and always closes the connection.
    """
    return psycopg.connect(get_database_url(), row_factory=dict_row, connect_timeout=5)
