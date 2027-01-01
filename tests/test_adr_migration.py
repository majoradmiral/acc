import sqlite3

from app.db import connect, save_case
from app.db.adr import load_state, save_event, save_state
from app.db.migrations import MIGRATIONS, SCHEMA_VERSION
from app.domain.adr import AdrStatus
from app.domain.state_machine import Case


def test_fresh_database_migrates_adr_state_and_events(database_path):
    connection = connect(database_path)
    try:
        save_case(connection, Case("C-ADR-MIGRATION"))
        save_state(
            connection,
            "C-ADR-MIGRATION",
            AdrStatus.MEDIATOR_APPOINTED.value,
            mediator={"mediator_id": "MED-1"},
        )
        save_event(
            connection,
            case_id="C-ADR-MIGRATION",
            event_type="mediator_appointed",
            actor_kind="ADR_OFFICER",
            actor_id="officer-1",
            occurred_at="2027-01-01T10:00:00+00:00",
            due_at=None,
            payload={"mediator_id": "MED-1"},
        )

        assert load_state(connection, "C-ADR-MIGRATION") == {
            "case_id": "C-ADR-MIGRATION",
            "status": AdrStatus.MEDIATOR_APPOINTED.value,
            "mediator": {"mediator_id": "MED-1"},
            "terms": None,
            "breach": None,
        }
        assert connection.execute(
            "SELECT event_type FROM adr_events WHERE case_id = ?",
            ("C-ADR-MIGRATION",),
        ).fetchone()["event_type"] == "mediator_appointed"
        assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    finally:
        connection.close()


def test_existing_schema_upgrades_with_adr_tables(database_path):
    legacy = sqlite3.connect(database_path)
    try:
        for version, statement in enumerate(MIGRATIONS[:-1], start=1):
            legacy.executescript(statement)
            legacy.execute(f"PRAGMA user_version = {version}")
    finally:
        legacy.close()

    connection = connect(database_path)
    try:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {"adr_events", "adr_state"} <= tables
        assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    finally:
        connection.close()
