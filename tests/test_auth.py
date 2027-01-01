from app.auth import DemoIdentityProvider
from app.domain.state_machine import Role


def test_case_api_requires_demo_session(client):
    client.headers.pop("Authorization")
    assert client.get("/grounds").status_code == 200
    response = client.get("/cases")
    assert response.status_code == 401


def test_case_api_rejects_invalid_demo_session(client):
    response = client.get("/cases", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 401


def test_demo_session_unlocks_protected_api(client):
    login = client.post("/auth/demo", json={"role": "INVESTIGATOR"})

    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    response = client.get(
        "/cases",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()
    identity = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert identity.json() == {
        "subject": "demo:investigator",
        "role": "INVESTIGATOR",
        "simulation_only": True,
    }


def test_demo_session_rejects_unknown_role(client):
    response = client.post("/auth/demo", json={"role": "ROOT"})
    assert response.status_code == 422


def test_demo_sessions_expire(monkeypatch):
    now = 100.0
    monkeypatch.setattr("app.auth.time.monotonic", lambda: now)
    provider = DemoIdentityProvider(lifetime_seconds=10)
    token, _ = provider.create_session(Role.INVESTIGATOR)

    now += 11
    assert provider.authenticate(token) is None
