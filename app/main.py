from datetime import datetime
from decimal import Decimal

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


@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
    except psycopg.OperationalError:
        raise HTTPException(status_code=503, detail="Database unavailable")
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