import psycopg
import pytest

from app import db


def create(client, customer, recipient, amount):
    return client.post(
        "/transfers",
        json={"customerId": customer, "recipientId": recipient, "amount": amount},
    )


def set_created_at(transfer_id, sql_interval):
    """Move a transfer back in time, so ordering can be tested."""
    with db.get_connection() as conn:
        conn.execute(
            "UPDATE transfers SET created_at = now() - %s::interval WHERE id = %s",
            (sql_interval, transfer_id),
        )


# ---------------------------------------------------------------- GET /health

def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_503_when_database_unreachable(client, monkeypatch):
    monkeypatch.setenv("DB_PORT", "1")  # nothing listens on port 1
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["status"] == "error"


# ------------------------------------------------------------ POST /transfers

def test_create_transfer(client, data):
    response = create(client, data["alice"], data["alice_recipient"], 100)
    assert response.status_code == 201
    body = response.json()
    assert body["customerId"] == data["alice"]
    assert body["recipientId"] == data["alice_recipient"]
    assert body["amount"] == "100.00"
    assert body["fee"] == "3.00"
    assert body["total"] == "103.00"
    assert body["status"] == "PENDING"
    assert "createdAt" in body


def test_create_transfer_applies_minimum_fee(client, data):
    body = create(client, data["alice"], data["alice_recipient"], "50.00").json()
    assert body["fee"] == "2.00"
    assert body["total"] == "52.00"


@pytest.mark.parametrize("amount", [10, "10.00", 1000, "1000.00"])
def test_amount_limits_are_allowed(client, data, amount):
    assert create(client, data["alice"], data["alice_recipient"], amount).status_code == 201


@pytest.mark.parametrize("amount", [9.99, 1000.01, 0, -50, "10.001", "abc", None])
def test_invalid_amount_returns_400(client, data, amount):
    response = create(client, data["alice"], data["alice_recipient"], amount)
    assert response.status_code == 400
    assert "amount" in response.json()["detail"]


def test_missing_fields_return_400(client, data):
    response = client.post("/transfers", json={"amount": 100})
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "customerId" in detail and "recipientId" in detail


def test_unknown_field_returns_400(client, data):
    response = client.post(
        "/transfers",
        json={"customerId": data["alice"], "recipientId": data["alice_recipient"],
              "amount": 100, "fee": 0},
    )
    assert response.status_code == 400


def test_unknown_customer_returns_400(client, data):
    response = create(client, 999, data["alice_recipient"], 100)
    assert response.status_code == 400
    assert "customer 999 does not exist" in response.json()["detail"]


def test_recipient_of_another_customer_returns_400(client, data):
    response = create(client, data["alice"], data["bob_recipient"], 100)
    assert response.status_code == 400
    assert "does not belong to customer" in response.json()["detail"]


def test_database_also_blocks_recipient_of_another_customer(data):
    """Even if the API check were removed, the composite foreign key refuses it."""
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        with db.get_connection() as conn:
            conn.execute(
                "INSERT INTO transfers (customer_id, recipient_id, amount, fee, total) "
                "VALUES (%s, %s, 100, 3, 103)",
                (data["alice"], data["bob_recipient"]),
            )


# ------------------------------------------------------- GET /transfers/{id}

def test_get_transfer(client, data):
    created = create(client, data["alice"], data["alice_recipient"], 250).json()
    response = client.get(f"/transfers/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_missing_transfer_returns_404(client, data):
    assert client.get("/transfers/999999").status_code == 404


def test_get_transfer_with_bad_id_returns_400(client, data):
    assert client.get("/transfers/abc").status_code == 400


def test_responses_never_include_sensitive_customer_data(client, data):
    body = create(client, data["alice"], data["alice_recipient"], 100).text
    assert "TEST-0001" not in body          # national ID
    assert "1 Test Rd" not in body          # address


# ----------------------------------------------- PATCH /transfers/{id}/cancel

def test_cancel_pending_transfer(client, data):
    created = create(client, data["alice"], data["alice_recipient"], 100).json()
    response = client.patch(f"/transfers/{created['id']}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_cancel_twice_returns_409(client, data):
    created = create(client, data["alice"], data["alice_recipient"], 100).json()
    client.patch(f"/transfers/{created['id']}/cancel")
    response = client.patch(f"/transfers/{created['id']}/cancel")
    assert response.status_code == 409
    assert "CANCELLED" in response.json()["detail"]


def test_cancel_paid_transfer_returns_409(client, data):
    created = create(client, data["alice"], data["alice_recipient"], 100).json()
    with db.get_connection() as conn:
        conn.execute("UPDATE transfers SET status = 'PAID' WHERE id = %s", (created["id"],))
    assert client.patch(f"/transfers/{created['id']}/cancel").status_code == 409


def test_cancel_missing_transfer_returns_404(client, data):
    assert client.patch("/transfers/999999/cancel").status_code == 404


# -------------------------------------------- GET /customers/{id}/transfers

def test_list_customer_transfers_newest_first(client, data):
    oldest = create(client, data["alice"], data["alice_recipient"], 10).json()
    middle = create(client, data["alice"], data["alice_recipient"], 20).json()
    newest = create(client, data["alice"], data["alice_recipient"], 30).json()
    create(client, data["bob"], data["bob_recipient"], 40)  # Bob's: must not appear
    set_created_at(oldest["id"], "2 hours")
    set_created_at(middle["id"], "1 hour")

    response = client.get(f"/customers/{data['alice']}/transfers")
    assert response.status_code == 200
    assert [t["id"] for t in response.json()] == [newest["id"], middle["id"], oldest["id"]]


def test_list_customer_transfers_with_status_filter(client, data):
    kept = create(client, data["alice"], data["alice_recipient"], 10).json()
    cancelled = create(client, data["alice"], data["alice_recipient"], 20).json()
    client.patch(f"/transfers/{cancelled['id']}/cancel")

    pending = client.get(f"/customers/{data['alice']}/transfers?status=PENDING").json()
    assert [t["id"] for t in pending] == [kept["id"]]

    cancelled_list = client.get(f"/customers/{data['alice']}/transfers?status=CANCELLED").json()
    assert [t["id"] for t in cancelled_list] == [cancelled["id"]]


def test_list_customer_with_no_transfers_returns_empty_list(client, data):
    response = client.get(f"/customers/{data['bob']}/transfers")
    assert response.status_code == 200
    assert response.json() == []


def test_list_with_invalid_status_returns_400(client, data):
    response = client.get(f"/customers/{data['alice']}/transfers?status=DONE")
    assert response.status_code == 400
    assert "status" in response.json()["detail"]


def test_list_for_missing_customer_returns_404(client, data):
    assert client.get("/customers/999999/transfers").status_code == 404
