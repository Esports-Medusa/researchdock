"""Transactional, checksum-checked forward migrations for an explicit project DB."""
import hashlib
import os
from pathlib import Path
import psycopg


def migrate(dsn):
    with psycopg.connect(dsn) as conn:
        if conn.info.dbname != "researchdock":
            raise ValueError("refusing a database other than researchdock")
        conn.execute("SELECT pg_advisory_xact_lock(72644301)")
        conn.execute("CREATE SCHEMA IF NOT EXISTS researchdock")
        conn.execute("CREATE TABLE IF NOT EXISTS researchdock.schema_migrations "
                     "(name text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())")
        files = sorted((Path(__file__).parent / "migrations").glob("*.sql"))
        known = dict(conn.execute("SELECT name,sha256 FROM researchdock.schema_migrations").fetchall())
        if set(known) - {file.name for file in files}:
            raise ValueError("database has unknown migrations")
        applied = []
        for file in files:
            source = file.read_bytes()
            checksum = hashlib.sha256(source).hexdigest()
            if file.name in known:
                if known[file.name] != checksum:
                    raise ValueError("applied migration checksum mismatch")
                continue
            conn.execute(source.decode("utf-8"))
            conn.execute("INSERT INTO researchdock.schema_migrations(name,sha256) VALUES (%s,%s)", (file.name, checksum))
            applied.append(file.name)
    return applied


if __name__ == "__main__":
    print(migrate(os.environ["RESEARCHDOCK_MIGRATION_URL"]))
