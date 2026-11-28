"""Shared fixtures backed by an isolated, temporary SQLite database."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import api
from app.db import connect
from app.services.seed import seed_benchmark_cases


@pytest.fixture
def database_path(tmp_path, monkeypatch):
    path = str(tmp_path / "workbench.db")
    monkeypatch.setenv("ACC_DATABASE", path)
    return path


@pytest.fixture
def client(database_path):
    connection = connect(database_path)
    seed_benchmark_cases(connection)
    connection.close()
    with TestClient(api.app) as test_client:
        yield test_client
