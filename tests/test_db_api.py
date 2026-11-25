from fastapi.testclient import TestClient
import tempfile

from app import api


def test_seed_and_golden_ledger(tmp_path, monkeypatch):
    monkeypatch.setenv("ACC_DATABASE", str(tmp_path / "test.db"))
    import importlib
    module = importlib.reload(api)
    client = TestClient(module.app)
    with client:
        response = client.get("/cases/C-GOLDEN")
        assert response.status_code == 200
        ledger = client.get("/cases/C-GOLDEN/ledger")
        assert ledger.status_code == 200
        assert ledger.json()["unaccounted_gap"] == "3300000"
        assert ledger.json()["complete"]
