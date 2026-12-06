import sqlite3
from pathlib import Path

DEFAULT_DATABASE_PATH = Path("data/voiceguard.db")


def get_connection(database_path: str | Path = DEFAULT_DATABASE_PATH):
    """
    Create a SQLite connection and enable foreign-key enforcement.
    """

    database_path = Path(database_path)

    # Create the parent directory if it does not exist.
    if str(database_path) != ":memory:":
        database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(database_path),
        timeout=10,
    )

    connection.row_factory = sqlite3.Row

    # SQLite does not enforce foreign keys by default.
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database(database_path: str | Path = DEFAULT_DATABASE_PATH):
    """
    Create the conversations and violations tables.
    """

    connection = get_connection(database_path)

    try:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    call_id TEXT PRIMARY KEY,
                    payload_hash TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    customer_id_hash TEXT NOT NULL,
                    transcript TEXT NOT NULL,
                    risk_score INTEGER NOT NULL
                        CHECK (risk_score BETWEEN 0 AND 100),
                    risk_level TEXT NOT NULL
                        CHECK (
                            risk_level IN (
                                'LOW',
                                'MEDIUM',
                                'HIGH',
                                'CRITICAL'
                            )
                        ),
                    compliant INTEGER NOT NULL
                        CHECK (compliant IN (0, 1)),
                    requires_escalation INTEGER NOT NULL
                        CHECK (requires_escalation IN (0, 1)),
                    created_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS violations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    call_id TEXT NOT NULL,
                    policy_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    severity TEXT NOT NULL
                        CHECK (
                            severity IN (
                                'Critical',
                                'High',
                                'Medium',
                                'Low'
                            )
                        ),
                    evidence TEXT NOT NULL,
                    description TEXT NOT NULL,
                    FOREIGN KEY (call_id)
                        REFERENCES conversations(call_id)
                        ON DELETE CASCADE
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_violations_call_id
                ON violations(call_id)
            """)

    finally:
        connection.close()
