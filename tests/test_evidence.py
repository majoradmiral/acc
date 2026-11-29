"""Evidence integrity and tamper detection tests."""
from __future__ import annotations

from pathlib import Path


def _upload(client, case_id="C-EVID", evidence_id="EV-1", filename="note.txt",
            data=b"original bytes", uploaded_by="officer-1"):
    return client.post(
        f"/cases/{case_id}/evidence",
        params={"evidence_id": evidence_id, "uploaded_by": uploaded_by},
        files={"file": (filename, data, "text/plain")},
    )


def test_evidence_verify_detects_intact_and_tampered_file(client):
    assert client.post("/cases", params={"case_id": "C-EVID"}).status_code == 200
    upload = _upload(client)
    assert upload.status_code == 200, upload.text
    sha = upload.json()["sha256"]

    ok = client.post("/cases/C-EVID/evidence/EV-1/verify")
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["verified"] is True
    assert body["sha256"] == sha
    assert body["case_id"] == "C-EVID"
    assert body["evidence_id"] == "EV-1"

    # Simulate tampering: modify the stored bytes on disk.
    evidence_path = Path("uploads") / "C-EVID" / sha
    assert evidence_path.exists()
    evidence_path.write_bytes(b"tampered bytes")

    tampered = client.post("/cases/C-EVID/evidence/EV-1/verify")
    assert tampered.status_code == 200, tampered.text
    tampered_body = tampered.json()
    assert tampered_body["verified"] is False
    assert tampered_body["sha256"] == sha
    assert tampered_body["actual_sha256"] != sha


def test_evidence_verify_missing_returns_404(client):
    assert client.post("/cases", params={"case_id": "C-EVID404"}).status_code == 200
    response = client.post("/cases/C-EVID404/evidence/EV-MISSING/verify")
    assert response.status_code == 404
