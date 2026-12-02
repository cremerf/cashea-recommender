"""Postgres connection built from the POSTGRES_* environment variables."""

import os
from collections.abc import Mapping

import psycopg2


def connection_kwargs(env: Mapping[str, str] = os.environ) -> dict:
    return {
        "host": env.get("POSTGRES_HOST", "localhost"),
        "port": int(env.get("POSTGRES_PORT", "5432")),
        "dbname": env["POSTGRES_DB"],
        "user": env["POSTGRES_USER"],
        "password": env["POSTGRES_PASSWORD"],
    }


def connect() -> "psycopg2.extensions.connection":
    return psycopg2.connect(**connection_kwargs())
