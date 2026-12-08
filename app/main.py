from datetime import datetime
from decimal import Decimal
from datetime import datetime
from decimal import Decimal
from typing import Literal

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.db import get_connection
from app.fees import calculate_fee

app = FastAPI(title="Wiremit Transfers API")

TRANSFER_COLUMNS = """
    id, customer_id AS "customerId", recipient_id AS "recipientId",
    amount, fee, total, status, created_at AS "createdAt"
"""


class TransferRequest(BaseModel):
    customerId: int
    recipientId: int
    amount: Decimal = Field(ge=10, le=1000, decimal_places=2)


class TransferResponse(BaseModel):
    id: int
    customerId: int
    recipientId: int
    amount: Decimal
    fee: Decimal
    total: Decimal
    status: str
    createdAt: datetime


@app.exception_handler(RequestValidationError)
def invalid_input(request, exc):
    """Return 400 with a clear message instead of FastAPI's default 422."""
    error = exc.errors()[0]
    field = ".".join(str(part) for part in error["loc"])
    return JSONResponse(status_code=400, content={"detail": f"{field}: {error['msg']}"})


@app.exception_handler(psycopg.OperationalError)
def database_unavailable(request, exc):
    """Return 503 from any endpoint when the database can't be reached."""
    return JSONResponse(status_code=503, content={"detail": "Database unavailable"})


@app.get("/health")
def health():
    with get_connection() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}


@app.post("/transfers", status_code=201, response_model=TransferResponse)
def create_transfer(body: TransferRequest):
    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (body.customerId,)
        ).fetchone()
        if customer is None:
            raise HTTPException(status_code=400, detail="Customer does not exist")

        recipient = conn.execute(
            "SELECT id FROM recipients WHERE id = %s AND customer_id = %s",
            (body.recipientId, body.customerId),
        ).fetchone()
        if recipient is None:
            raise HTTPException(
                status_code=400, detail="Recipient does not belong to this customer"
            )

        fee = calculate_fee(body.amount)
        total = body.amount + fee

        return conn.execute(
            f"""
            INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
            VALUES (%s, %s, %s, %s, %s, 'PENDING')
            RETURNING {TRANSFER_COLUMNS}
            """,
            (body.customerId, body.recipientId, body.amount, fee, total),
        ).fetchone()


@app.get("/transfers/{transfer_id}", response_model=TransferResponse)
def get_transfer(transfer_id: int):
    with get_connection() as conn:
        transfer = conn.execute(
            f"SELECT {TRANSFER_COLUMNS} FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return transfer


@app.patch("/transfers/{transfer_id}/cancel", response_model=TransferResponse)
def cancel_transfer(transfer_id: int):
    with get_connection() as conn:
        # One statement checks and changes the status, so two requests can't clash.
        cancelled = conn.execute(
            f"""
            UPDATE transfers SET status = 'CANCELLED'
            WHERE id = %s AND status = 'PENDING'
            RETURNING {TRANSFER_COLUMNS}
            """,
            (transfer_id,),
        ).fetchone()
    if cancelled is not None:
        return cancelled

    # Nothing changed: the transfer is either missing (404) or not PENDING (409).
    transfer = get_transfer(transfer_id)
    raise HTTPException(
        status_code=409,
        detail=f"Only PENDING transfers can be cancelled. This one is {transfer['status']}",
    )


@app.get("/customers/{customer_id}/transfers", response_model=list[TransferResponse])
def list_customer_transfers(
    customer_id: int,
    status: Literal["PENDING", "PAID", "FAILED", "CANCELLED"] | None = None,
):
    query = f"SELECT {TRANSFER_COLUMNS} FROM transfers WHERE customer_id = %s"
    params = [customer_id]
    if status is not None:
        query += " AND status = %s"
        params.append(status)
    query += " ORDER BY created_at DESC, id DESC"

    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (customer_id,)
        ).fetchone()
        if customer is None:
            raise HTTPException(status_code=404, detail="Customer not found")
        return conn.execute(query, params).fetchall()