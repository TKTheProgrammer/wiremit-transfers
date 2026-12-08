import pytest


def create_transfer(client, customer_id=1, recipient_id=1, amount=100):
    body = {"customerId": customer_id, "recipientId": recipient_id, "amount": amount}
    return client.post("/transfers", json=body)


# GET /health


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_503_when_database_is_down(client, monkeypatch):
    monkeypatch.setenv("DB_PORT", "1")  # nothing is listening on this port
    assert client.get("/health").status_code == 503


# POST /transfers


def test_create_transfer(client):
    response = create_transfer(client, amount=100)
    assert response.status_code == 201
    transfer = response.json()
    assert transfer["amount"] == "100.00"
    assert transfer["fee"] == "3.00"
    assert transfer["total"] == "103.00"
    assert transfer["status"] == "PENDING"


@pytest.mark.parametrize("amount", [10, 1000])
def test_create_transfer_accepts_the_limits(client, amount):
    assert create_transfer(client, amount=amount).status_code == 201


@pytest.mark.parametrize("amount", [9.99, 1000.01, -50, 10.005, "abc", None])
def test_create_transfer_rejects_invalid_amount(client, amount):
    response = create_transfer(client, amount=amount)
    assert response.status_code == 400
    assert "amount" in response.json()["detail"]


def test_create_transfer_rejects_unknown_customer(client):
    response = create_transfer(client, customer_id=999)
    assert response.status_code == 400
    assert response.json()["detail"] == "Customer does not exist"


def test_create_transfer_rejects_another_customers_recipient(client):
    response = create_transfer(client, customer_id=1, recipient_id=3)
    assert response.status_code == 400
    assert response.json()["detail"] == "Recipient does not belong to this customer"


# GET /transfers/{id}


def test_get_transfer(client):
    created = create_transfer(client).json()
    response = client.get(f"/transfers/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_transfer(client):
    assert client.get("/transfers/999999").status_code == 404


# PATCH /transfers/{id}/cancel


def test_cancel_only_works_once(client):
    transfer_id = create_transfer(client).json()["id"]

    first = client.patch(f"/transfers/{transfer_id}/cancel")
    assert first.status_code == 200
    assert first.json()["status"] == "CANCELLED"

    second = client.patch(f"/transfers/{transfer_id}/cancel")
    assert second.status_code == 409


def test_cancel_unknown_transfer(client):
    assert client.patch("/transfers/999999/cancel").status_code == 404


# GET /customers/{id}/transfers (customer 2 has transfers 6, 7 and 8 in seed.sql)


def test_list_transfers_newest_first(client):
    response = client.get("/customers/2/transfers")
    assert response.status_code == 200
    assert [transfer["id"] for transfer in response.json()] == [6, 8, 7]


def test_list_transfers_filtered_by_status(client):
    response = client.get("/customers/2/transfers?status=FAILED")
    assert [transfer["id"] for transfer in response.json()] == [8]


def test_list_transfers_rejects_invalid_status(client):
    assert client.get("/customers/2/transfers?status=DONE").status_code == 400


def test_list_transfers_for_unknown_customer(client):
    assert client.get("/customers/999/transfers").status_code == 404