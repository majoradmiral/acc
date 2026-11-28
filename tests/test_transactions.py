from concurrent.futures import ThreadPoolExecutor

import pytest

from app.db import connect, load_case, save_case, transaction
from app.db.migrations import SCHEMA_VERSION
from app.domain.state_machine import Case, Role, State


def test_connection_pragmas_and_schema_version(database_path):
    connection = connect(database_path)
    try:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        assert connection.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
        assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    finally:
        connection.close()


def test_concurrent_writes_do_not_lose_updates(database_path):
    setup = connect(database_path)
    save_case(setup, Case("C-RACE"))
    setup.close()

    def add_guard(guard: str) -> None:
        connection = connect(database_path)
        try:
            with transaction(connection):
                current = load_case(connection, "C-RACE")
                current.flags.add(guard)
                save_case(connection, current)
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(add_guard, ("guard-1", "guard-2", "guard-3")))

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-RACE").flags == {
            "guard-1", "guard-2", "guard-3"
        }
    finally:
        connection.close()


def test_transition_chain_is_valid(database_path):
    connection = connect(database_path)
    try:
        case = Case("C-CHAIN")
        case.flags.update({"jurisdiction_confirmed_by_human", "notice_approved"})
        save_case(connection, case)
        with transaction(connection):
            current = load_case(connection, "C-CHAIN")
            current.apply("register", "reg-1", Role.REGISTRY)
            current.apply("issue_notice", "inv-1", Role.INVESTIGATOR)
            current.apply("begin_investigation", "inv-1", Role.INVESTIGATOR)
            save_case(connection, current)

        final = load_case(connection, "C-CHAIN")
        assert [entry["seq"] for entry in final.audit] == [1, 2, 3]
        assert final.verify_audit()
    finally:
        connection.close()


def test_rollback_leaves_case_unchanged(database_path):
    setup = connect(database_path)
    save_case(setup, Case("C-ROLLBACK"))
    setup.close()

    connection = connect(database_path)
    try:
        with pytest.raises(RuntimeError, match="boom"):
            with transaction(connection):
                current = load_case(connection, "C-ROLLBACK")
                current.flags.add("sentinel")
                save_case(connection, current)
                raise RuntimeError("boom")
    finally:
        connection.close()

    connection = connect(database_path)
    try:
        restored = load_case(connection, "C-ROLLBACK")
        assert restored.flags == set()
        assert restored.state == State.SUBMITTED
    finally:
        connection.close()


def test_rejected_transition_does_not_change_state(client):
    response = client.post(
        "/cases/C-GOLDEN/transitions",
        json={"action": "file_charges", "actor_id": "pros-1", "actor_role": "PROSECUTOR"},
    )
    assert response.status_code == 409
    assert client.get("/cases/C-GOLDEN").json()["state"] == State.SUBMITTED.value


def test_reseeding_preserves_existing_case_work(client, database_path):
    from app.services.seed import seed_benchmark_cases

    client.post(
        "/cases/C-GOLDEN/guards",
        json={"guard": "ledger_reviewed", "actor_id": "inv-1", "actor_role": "INVESTIGATOR"},
    )
    connection = connect(database_path)
    try:
        seed_benchmark_cases(connection)
    finally:
        connection.close()

    case = client.get("/cases/C-GOLDEN").json()
    assert "ledger_reviewed" in case["flags"]
