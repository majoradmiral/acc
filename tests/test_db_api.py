from concurrent.futures import ThreadPoolExecutor

from app.db import connect
from app.domain.state_machine import State


def test_request_connection_can_cross_fastapi_worker_threads(database_path):
    connection = connect(database_path)
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            result = executor.submit(
                lambda: connection.execute("SELECT 1").fetchone()[0]
            ).result()
        assert result == 1
    finally:
        connection.close()


def test_seed_and_golden_ledger(client):
    response = client.get("/cases/C-GOLDEN")
    assert response.status_code == 200
    assert response.json()["state"] == State.SUBMITTED.value

    ledger = client.get("/cases/C-GOLDEN/ledger")
    assert ledger.status_code == 200
    assert ledger.json()["unaccounted_gap"] == "3300000"
    assert ledger.json()["complete"]


def test_cases_are_persisted_and_isolated(client, database_path):
    created = client.post("/cases", params={"case_id": "C-NEW"})
    assert created.status_code == 200
    assert client.post("/cases", params={"case_id": "C-NEW"}).status_code == 409

    connection = connect(database_path)
    try:
        row = connection.execute(
            "SELECT state FROM cases WHERE id = ?", ("C-NEW",)
        ).fetchone()
        assert row["state"] == State.SUBMITTED.value
    finally:
        connection.close()
