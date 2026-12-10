"""Wiremit transfers API.

Run locally:  uvicorn app.main:app --reload
Docs:         http://localhost:8000/docs
"""

import os

import psycopg
from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.db import get_connection
from app.fees import calculate_fee
from app.models import MAX_ID, CreateTransferRequest, Transfer, TransferStatus

app = FastAPI(title="Wiremit Transfers API", version="1.0.0")

# The Next.js frontend runs on a different port (3000), so the browser needs
# permission (CORS) to call this API. Only the listed origins are allowed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)

# Columns returned for a transfer. Customer details such as national_id and
# address are deliberately never selected by any endpoint.
TRANSFER_COLUMNS = "id, customer_id, recipient_id, amount, fee, total, status, created_at"

TransferId = Path(gt=0, le=MAX_ID, description="Transfer ID")
CustomerId = Path(gt=0, le=MAX_ID, description="Customer ID")


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc: RequestValidationError):
    """FastAPI answers bad input with 422 by default; the brief asks for 400
    with a clear message, e.g. "amount: Input should be less than or equal to 1000"."""
    messages = []
    for error in exc.errors():
        # loc looks like ("body", "amount") - drop the "body"/"path"/"query" part.
        field = ".".join(str(part) for part in error["loc"][1:]) or "body"
        messages.append(f"{field}: {error['msg']}")
    return JSONResponse(status_code=400, content={"detail": "; ".join(messages)})


@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
    except psycopg.OperationalError:
        return JSONResponse(
            status_code=503,
            content={"status": "error", "detail": "database unreachable"},
        )
    return {"status": "ok"}


@app.post("/transfers", status_code=201, response_model=Transfer)
def create_transfer(body: CreateTransferRequest):
    fee = calculate_fee(body.amount)
    total = body.amount + fee

    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (body.customerId,)
        ).fetchone()
        if customer is None:
            raise HTTPException(400, f"customer {body.customerId} does not exist")

        recipient = conn.execute(
            "SELECT id FROM recipients WHERE id = %s AND customer_id = %s",
            (body.recipientId, body.customerId),
        ).fetchone()
        if recipient is None:
            raise HTTPException(
                400,
                f"recipient {body.recipientId} does not exist "
                f"or does not belong to customer {body.customerId}",
            )

        row = conn.execute(
            f"""INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
                VALUES (%s, %s, %s, %s, %s, 'PENDING')
                RETURNING {TRANSFER_COLUMNS}""",
            (body.customerId, body.recipientId, body.amount, fee, total),
        ).fetchone()

    return Transfer.from_row(row)


@app.get("/transfers/{transfer_id}", response_model=Transfer)
def get_transfer(transfer_id: int = TransferId):
    with get_connection() as conn:
        row = conn.execute(
            f"SELECT {TRANSFER_COLUMNS} FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(404, f"transfer {transfer_id} not found")
    return Transfer.from_row(row)


@app.patch("/transfers/{transfer_id}/cancel", response_model=Transfer)
def cancel_transfer(transfer_id: int = TransferId):
    with get_connection() as conn:
        # One atomic statement: only a PENDING transfer can change, so two
        # cancel requests arriving at the same moment cannot both succeed.
        row = conn.execute(
            f"""UPDATE transfers SET status = 'CANCELLED'
                WHERE id = %s AND status = 'PENDING'
                RETURNING {TRANSFER_COLUMNS}""",
            (transfer_id,),
        ).fetchone()
        if row is not None:
            return Transfer.from_row(row)

        # Nothing changed: work out whether it is missing or not PENDING.
        existing = conn.execute(
            "SELECT status FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()

    if existing is None:
        raise HTTPException(404, f"transfer {transfer_id} not found")
    raise HTTPException(
        409,
        f"transfer {transfer_id} is {existing['status']}; only PENDING transfers can be cancelled",
    )


@app.get("/customers/{customer_id}/transfers", response_model=list[Transfer])
def list_customer_transfers(
    customer_id: int = CustomerId,
    status: TransferStatus | None = Query(default=None, description="Optional status filter"),
):
    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (customer_id,)
        ).fetchone()
        if customer is None:
            raise HTTPException(404, f"customer {customer_id} not found")

        sql = f"SELECT {TRANSFER_COLUMNS} FROM transfers WHERE customer_id = %s"
        params: list = [customer_id]
        if status is not None:
            sql += " AND status = %s"
            params.append(status.value)
        sql += " ORDER BY created_at DESC, id DESC"  # id breaks ties between equal times

        rows = conn.execute(sql, params).fetchall()

    return [Transfer.from_row(row) for row in rows]
