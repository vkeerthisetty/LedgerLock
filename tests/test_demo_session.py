
import secrets

from fastapi.testclient import TestClient

from app.main import app


def start_admin(monkeypatch):
    password = secrets.token_urlsafe(24)
    monkeypatch.setenv("LEDGERLOCK_DEMO_PASSWORD", password)

    client = TestClient(app)
    response = client.post("/api/demo/start")
    assert response.status_code == 200

    login = client.post(
        "/api/demo/login",
        json={"username": "admin", "password": password},
    )
    assert login.status_code == 200

    return client, response.json()["records"]


def test_rejected_demo_login_keeps_visitor_permissions(monkeypatch):
    monkeypatch.setenv("LEDGERLOCK_DEMO_PASSWORD", secrets.token_urlsafe(24))
    with TestClient(app) as client:
        client.post("/api/demo/start")
        denied = client.post("/api/demo/login", json={
            "username": "admin", "password": secrets.token_urlsafe(20)
        })
        assert denied.status_code == 401
        assert client.get("/api/demo/ledger").json()["admin"] is False
        assert client.post("/api/demo/reset").status_code == 403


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
        assert first.request(
            method, base + route, json=body
        ).status_code == 403

    assert first.post(
        base + "login",
        json={"username": "admin", "password": password},
    ).is_success

    assert second.delete(base + "records/1").status_code == 403

    for record in original:
        route = base + "records/" + str(record["sequence"])

        assert first.patch(
            route, json={"action": "Demo change"}
        ).is_success

        result = first.post(base + "verify").json()
        assert result["failed_position"] == record["sequence"]

        assert first.post(base + "reset").json()["records"] == original

    assert first.delete(base + "records/5").is_success

    result = first.post(base + "verify").json()
    assert result["valid"]
    assert result["checkpoint_status"] == "invalid"

    assert len(second.get(base + "ledger").json()["records"]) == 5

    assert first.post(base + "logout").is_success
    assert first.post(base + "reset").status_code == 403


def test_demo_amount_edit_and_reset(monkeypatch):
    client, original = start_admin(monkeypatch)

    result = client.post("/api/demo/verify").json()
    assert result["chain_valid"]
    assert result["checkpoint_status"] == "valid"

    response = client.patch(
        "/api/demo/records/3",
        json={"amount": 750},
    )
    assert response.status_code == 200

    result = client.post("/api/demo/verify").json()
    assert not result["chain_valid"]
    assert result["failed_position"] == 3
    assert result["expected_sequence"] == 3
    assert result["observed_sequence"] == 3
    assert "stored hash" in result["message"]

    reset = client.post("/api/demo/reset")
    assert reset.status_code == 200
    assert reset.json()["records"] == original

    result = client.post("/api/demo/verify").json()
    assert result["chain_valid"]
    assert result["checkpoint_status"] == "valid"


def test_demo_middle_deletion_and_swap(monkeypatch):
    client, original = start_admin(monkeypatch)

    # Delete a middle record.
    response = client.delete("/api/demo/records/3")
    assert response.status_code == 200

    result = client.post("/api/demo/verify").json()
    assert not result["chain_valid"]
    assert result["failed_position"] == 3
    assert result["expected_sequence"] == 3
    assert result["observed_sequence"] == 4
    assert "Expected #3 but found #4" in result["message"]
    assert result["checkpoint_status"] == "invalid"

    # Restore the original records.
    assert client.post("/api/demo/reset").json()["records"] == original

    # Swap the first two records.
    response = client.post(
        "/api/demo/swap",
        json={"first_sequence": 1, "second_sequence": 2},
    )
    assert response.status_code == 200

    result = client.post("/api/demo/verify").json()
    assert not result["chain_valid"]
    assert result["failed_position"] == 1
    assert result["expected_sequence"] == 1
    assert result["observed_sequence"] == 2

    # The demo reference checkpoint checks the final record.
    # Swapping the first two records does not change that final record.
    assert result["checkpoint_status"] == "valid"


def test_demo_empty_ledger(monkeypatch):
    client, _ = start_admin(monkeypatch)

    # Delete all five records.
    for sequence in range(5, 0, -1):
        response = client.delete(f"/api/demo/records/{sequence}")
        assert response.status_code == 200

    result = client.post("/api/demo/verify").json()

    assert not result["valid"]
    assert not result["chain_valid"]
    assert result["checkpoint_status"] == "invalid"
    assert result["failed_position"] == 1
    assert result["expected_sequence"] == 1
    assert result["observed_sequence"] is None
    assert result["chain_message"] == "The ledger is empty."
