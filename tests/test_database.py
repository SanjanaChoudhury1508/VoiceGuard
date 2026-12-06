import sqlite3
from voiceguard.storage.database import (
    get_connection,
    initialize_database,
)


def test_database_initialization_creates_tables(tmp_path):
    database_path = tmp_path / "test_voiceguard.db"

    initialize_database(database_path)

    connection = get_connection(database_path)

    tables = connection.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
    """).fetchall()

    table_names = {row["name"] for row in tables}

    connection.close()

    assert "conversations" in table_names
    assert "violations" in table_names


def test_database_initialization_is_idempotent(tmp_path):
    database_path = tmp_path / "test_voiceguard.db"

    initialize_database(database_path)
    initialize_database(database_path)

    connection = get_connection(database_path)

    tables = connection.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
    """).fetchall()

    connection.close()

    table_names = {row["name"] for row in tables}

    assert "conversations" in table_names
    assert "violations" in table_names


def test_foreign_keys_are_enabled(tmp_path):
    database_path = tmp_path / "test_voiceguard.db"

    initialize_database(database_path)

    connection = get_connection(database_path)

    result = connection.execute(
        "PRAGMA foreign_keys"
    ).fetchone()[0]

    connection.close()

    assert result == 1


def test_database_rejects_duplicate_call_ids(tmp_path):
    database_path = tmp_path / "test_voiceguard.db"

    initialize_database(database_path)

    connection = get_connection(database_path)

    values = (
        "CALL_001",
        "hash123",
        "AGENT_01",
        "customer_hash",
        "[]",
        0,
        "LOW",
        1,
        0,
        "2026-12-05T12:00:00+00:00",
    )

    insert_query = """
        INSERT INTO conversations (
            call_id,
            payload_hash,
            agent_id,
            customer_id_hash,
            transcript,
            risk_score,
            risk_level,
            compliant,
            requires_escalation,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    connection.execute(insert_query, values)
    connection.commit()

    import pytest

    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(insert_query, values)

    connection.close()
