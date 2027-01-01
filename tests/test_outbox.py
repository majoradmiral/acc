from datetime import datetime, timedelta, timezone
import hashlib
import sqlite3

from app.db import connect
from app.db.migrations import MIGRATIONS, SCHEMA_VERSION
from app.services import integration


def queue_event(client, case_id="C-GOLDEN"):
    response = client.post(
        f"/cases/{case_id}/sync",
        params={"adapter": "ecitizen", "event_type": "test_delivery"},
    )
    assert response.status_code == 200, response.text
    return response.json()["outbox_id"]


def event_for(client, event_id):
    events = client.get("/events").json()
    return next(event for event in events if event["id"] == event_id)


def sign_in_as(client, role):
    response = client.post("/auth/demo", json={"role": role})
    assert response.status_code == 200
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"


def test_outbox_list_stats_and_processor_report_mock_delivery(client):
    event_id = queue_event(client)
    queued = event_for(client, event_id)
    assert queued["delivery_status"] == "PENDING"
    assert queued["attempts"] == 0
    assert queued["last_error"] is None
    assert queued["delivered_at"] is None

    stats = client.get("/outbox/stats")
    assert stats.status_code == 200, stats.text
    assert stats.json()["pending"] == 1

    processed = client.post("/outbox/process", params={"limit": 10})
    assert processed.status_code == 200, processed.text
    assert processed.json()["processed"] == 1
    assert processed.json()["delivered"] == 1
    assert processed.json()["retry_scheduled"] == 0
    assert processed.json()["dead_lettered"] == 0

    delivered = event_for(client, event_id)
    assert delivered["delivery_status"] == "DELIVERED"
    assert delivered["attempts"] == 1
    assert delivered["delivered_at"]
    assert delivered["emitted"] is True
    stats = client.get("/outbox/stats").json()
    assert stats["pending"] == 0
    assert stats["delivered"] == 1


def test_failed_delivery_retries_then_dead_letters_and_can_be_retried(
    client, database_path, monkeypatch
):
    from app.adapters import ECitizenAdapter

    event_id = queue_event(client)
    monkeypatch.setattr(integration, "OUTBOX_MAX_ATTEMPTS", 2)

    def fail_delivery(self, *, event_id, event_type, payload):
        raise RuntimeError("sensitive upstream response")

    monkeypatch.setattr(ECitizenAdapter, "deliver", fail_delivery)

    first = client.post("/outbox/process")
    assert first.status_code == 200, first.text
    assert first.json()["retry_scheduled"] == 1
    queued = event_for(client, event_id)
    assert queued["delivery_status"] == "PENDING"
    assert queued["attempts"] == 1
    assert "sensitive upstream response" not in queued["last_error"]
    assert queued["next_attempt_at"]

    not_due = client.post("/outbox/process")
    assert not_due.status_code == 200
    assert not_due.json()["processed"] == 0
    assert event_for(client, event_id)["attempts"] == 1

    connection = connect(database_path)
    try:
        connection.execute(
            "UPDATE integration_outbox SET next_attempt_at = ? WHERE id = ?",
            (
                (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(),
                event_id,
            ),
        )
    finally:
        connection.close()

    second = client.post("/outbox/process")
    assert second.status_code == 200
    assert second.json()["dead_lettered"] == 1
    failed = event_for(client, event_id)
    assert failed["delivery_status"] == "DEAD_LETTER"
    assert failed["attempts"] == 2
    assert client.get("/outbox/stats").json()["dead_letter"] == 1

    retry = client.post(f"/outbox/{event_id}/retry")
    assert retry.status_code == 200, retry.text
    assert retry.json()["delivery_status"] == "PENDING"
    assert retry.json()["attempts"] == 0
    assert retry.json()["audit_seq"]

    audit = client.get("/cases/C-GOLDEN").json()["audit"]
    retry_audit = next(
        entry for entry in audit if entry["action"] == "outbox_retry_requested"
    )
    assert retry_audit["details"]["outbox_id"] == event_id
    assert retry_audit["details"]["last_error_sha256"] == hashlib.sha256(
        failed["last_error"].encode("utf-8")
    ).hexdigest()
    expected_previous_hash = audit[-2]["hash"] if len(audit) > 1 else "0" * 64
    assert audit[-1]["prev_hash"] == expected_previous_hash

    monkeypatch.setattr(
        ECitizenAdapter,
        "deliver",
        lambda self, *, event_id, event_type, payload: None,
    )
    delivered = client.post("/outbox/process", params={"limit": 1})
    assert delivered.status_code == 200
    assert delivered.json()["delivered"] == 1
    assert event_for(client, event_id)["delivery_status"] == "DELIVERED"


def test_outbox_operations_require_superadmin(client):
    sign_in_as(client, "REGISTRY")
    assert client.get("/outbox/stats").status_code == 403
    assert client.post("/outbox/process").status_code == 403
    assert client.post("/outbox/1/retry").status_code == 403


def test_only_dead_letter_events_can_be_manually_retried(client):
    event_id = queue_event(client)
    response = client.post(f"/outbox/{event_id}/retry")
    assert response.status_code == 409


def test_outbox_recovers_expired_delivery_lease(client, database_path):
    event_id = queue_event(client)
    connection = connect(database_path)
    try:
        expired_at = (
            datetime.now(timezone.utc) - timedelta(seconds=301)
        ).isoformat()
        connection.execute(
            """UPDATE integration_outbox
               SET delivery_status = 'PROCESSING', attempts = 1,
                   processing_started_at = ?
               WHERE id = ?""",
            (expired_at, event_id),
        )
    finally:
        connection.close()

    processed = client.post("/outbox/process", params={"limit": 1})
    assert processed.status_code == 200, processed.text
    assert processed.json()["delivered"] == 1
    event = event_for(client, event_id)
    assert event["delivery_status"] == "DELIVERED"
    assert event["attempts"] == 2


def test_stale_delivery_completion_cannot_overwrite_a_newer_claim(
    client, database_path, monkeypatch
):
    from app.adapters import ECitizenAdapter

    event_id = queue_event(client)

    def replace_claim(self, *, event_id, event_type, payload):
        connection = self.connection
        connection.execute(
            """UPDATE integration_outbox SET processing_started_at = ?
               WHERE id = ?""",
            (
                (datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat(),
                event_id,
            ),
        )

    monkeypatch.setattr(ECitizenAdapter, "deliver", replace_claim)
    processed = client.post("/outbox/process", params={"limit": 1})

    assert processed.status_code == 200, processed.text
    assert processed.json()["results"] == [
        {"id": event_id, "status": "STALE_CLAIM"}
    ]
    event = event_for(client, event_id)
    assert event["delivery_status"] == "PROCESSING"
    assert event["emitted"] is False


def test_outbox_migration_preserves_events_and_marks_legacy_deliveries(database_path):
    legacy = sqlite3.connect(database_path)
    try:
        for version, statement in enumerate(MIGRATIONS[:-1], start=1):
            legacy.executescript(statement)
            legacy.execute(f"PRAGMA user_version = {version}")
        legacy.execute(
            "INSERT INTO cases (id, state, flags_json, audit_json, deadlines_json) "
            "VALUES ('C-OUTBOX-OLD', 'SUBMITTED', '[]', '[]', '{}')"
        )
        legacy.execute(
            """INSERT INTO integration_outbox
               (case_id, adapter, event_type, payload_json, emitted, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            ("C-OUTBOX-OLD", "ACC", "queued", "{}", 0, "2027-01-01T00:00:00"),
        )
        legacy.execute(
            """INSERT INTO integration_outbox
               (case_id, adapter, event_type, payload_json, emitted, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            ("C-OUTBOX-OLD", "ACC", "already_sent", "{}", 1, "2027-01-01T00:01:00"),
        )
        legacy.commit()
    finally:
        legacy.close()

    connection = connect(database_path)
    try:
        rows = connection.execute(
            """SELECT event_type, delivery_status, attempts, delivered_at
               FROM integration_outbox ORDER BY id"""
        ).fetchall()
        assert [
            (row["event_type"], row["delivery_status"], row["attempts"])
            for row in rows
        ] == [
            ("queued", "PENDING", 0),
            ("already_sent", "DELIVERED", 0),
        ]
        assert rows[0]["delivered_at"] is None
        assert rows[1]["delivered_at"] == "2027-01-01T00:01:00"
        assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    finally:
        connection.close()
