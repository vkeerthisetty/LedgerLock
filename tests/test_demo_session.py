import secrets

from fastapi.testclient import TestClient

from app.main import app


def test_private_demo_permissions_and_reference(monkeypatch):
    password = secrets.token_urlsafe(24)
    monkeypatch.setenv("LEDGERLOCK_DEMO_PASSWORD", password)
    first = TestClient(app)
    second = TestClient(app)
    base = "/api/demo/"
    original = first.post(base + "start").json()["records"]
    second.post(base + "start")
    for method, route, body in [
        ("PATCH", "records/1", {"action": "Edited"}),
        ("DELETE", "records/2", None),
        ("POST", "swap", {"first_sequence": 1, "second_sequence": 2}),
        ("POST", "reset", None),
    ]:
        assert first.request(method, base + route, json=body).status_code == 403
    assert first.post(base + "login", json={"username": "admin", "password": password}).is_success
    assert second.delete(base + "records/1").status_code == 403
    for row in original:
        route = base + "records/" + str(row["sequence"])
        assert first.patch(route, json={"action": "Demo change"}).is_success
        assert first.post(base + "verify").json()["failed_position"] == row["sequence"]
        assert first.post(base + "reset").json()["records"] == original
    assert first.delete(base + "records/5").is_success
    result = first.post(base + "verify").json()
    assert result["valid"] and result["checkpoint_status"] == "invalid"
    assert len(second.get(base + "ledger").json()["records"]) == 5
    assert first.post(base + "logout").is_success
    assert first.post(base + "reset").status_code == 403
