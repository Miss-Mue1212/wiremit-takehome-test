# Wiremit Transfers Service

The first version of a service that lets customers send USD to their saved recipients.
Wiremit charges **3% of the amount, minimum USD 2.00**. The customer pays amount + fee.
Amounts must be between USD 10 and USD 1,000.

**Stack:** Python 3.12 · FastAPI · PostgreSQL 16 · Next.js 16 · pytest · Docker Compose · GitHub Actions

---

## Quick start

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) and Git.

```bash
git clone <this-repo-url>
cd wiremit-transfers
cp .env.example .env          # then open .env and set your own DB_PASSWORD
docker compose up --build
```

That one command starts PostgreSQL, creates the tables (`db/schema.sql`), loads the sample
data (`db/seed.sql`), and starts the API and the web app.

- **Web app:** http://localhost:3000 (create, look up, list, filter and cancel transfers)
- API health check: http://localhost:8000/health
- Interactive API docs (try every endpoint in the browser): http://localhost:8000/docs

Stop with `Ctrl+C`. To start again **with fresh sample data**, run `docker compose down -v` first
(the schema and seed only load when the database is created for the first time).

---

## API

| Method | Endpoint | Success | Errors |
|---|---|---|---|
| GET | `/health` | `200 {"status": "ok"}` | `503` if the database can't be reached |
| POST | `/transfers` | `201` + the new transfer (status `PENDING`) | `400` invalid input, unknown customer, or recipient not owned by that customer |
| GET | `/transfers/{id}` | `200` + the transfer | `404` not found, `400` bad id |
| PATCH | `/transfers/{id}/cancel` | `200` + the cancelled transfer | `404` not found, `409` not `PENDING` |
| GET | `/customers/{id}/transfers?status=PENDING` | `200` + list, newest first | `404` unknown customer, `400` invalid status |

Example (macOS/Linux/Git Bash):

```bash
curl -X POST http://localhost:8000/transfers \
  -H "Content-Type: application/json" \
  -d '{"customerId": 1, "recipientId": 1, "amount": 100}'
```

```json
{"id": 13, "customerId": 1, "recipientId": 1, "amount": "100.00", "fee": "3.00",
 "total": "103.00", "status": "PENDING", "createdAt": "2026-12-08T19:05:24+02:00"}
```

Errors always look like `{"detail": "amount: Input should be less than or equal to 1000"}`.

---

## Running the SQL queries

The three queries for Task 1 are in [`db/queries.sql`](db/queries.sql). With the stack running:

```bash
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /sql/queries.sql'
```

(a) PENDING transfers older than 1 hour · (b) amount and fees per customer this month ·
(c) customers who have never sent a transfer.

---

## Running the tests

The tests use a real PostgreSQL (no mocks) but a **separate** database called `wiremit_test`,
so they never touch the demo data.

```bash
docker compose up -d db                 # start just the database
python -m venv .venv
source .venv/bin/activate               # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -v
```

- `tests/test_fees.py`: the fee function, including the five cases from the brief
- `tests/test_api.py`: every endpoint, the success paths and the error paths

GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs on every push:
1. the full test suite against a PostgreSQL service container
2. a production build of the Next.js frontend
3. a Docker Compose smoke test that starts the whole stack, calls `/health`, loads the web app,
   creates a transfer and runs the three queries

---

## Web frontend (Next.js)

A single page in [`frontend/`](frontend) that uses the API to:
- **send money**: shows the fee and total calculated by the API, or its error message
- **find a transfer** by ID
- **list a customer's transfers**, newest first, with a status filter and a **Cancel** button on
  PENDING transfers

The frontend contains **no money logic**. The API calculates and validates everything, and the
page displays amounts exactly as the API sends them (strings, never JavaScript floats).
Because the browser calls the API on a different port, the API allows that origin with CORS
(`CORS_ORIGINS`).

To run it without Docker while developing (with the API already running on port 8000):

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000
```

---

## Project structure

```
app/
  main.py      the API endpoints
  fees.py      the fixed fee calculation
  models.py    request/response shapes and validation
  db.py        database connection (settings from environment variables)
frontend/
  app/page.js  the page; components/ holds the form, lookup and list
  lib/api.js   every call to the API in one place
db/
  schema.sql   tables, keys, constraints, indexes
  seed.sql     fake sample data
  queries.sql  the three Task 1 queries
tests/         pytest tests
Dockerfile, docker-compose.yml, .env.example, .github/workflows/ci.yml
```

---

## Where I focused and why

**Backend and data.** <!-- Rewrite this section in your own words. -->
Money is the core of Wiremit's business, so I put most of my time into making it impossible
to store or return a wrong transfer:

- **Exact money.** `Decimal` in Python and `NUMERIC(12,2)` in PostgreSQL, never floats.
  Amounts are returned as strings (`"103.00"`) so a client can't lose cents.
- **Rules enforced twice.** The API validates input, and the database has its own constraints
  (allowed statuses, amount range, `total = amount + fee`). A composite foreign key
  `(recipient_id, customer_id) → recipients(id, customer_id)` means the database itself refuses
  a transfer to another customer's recipient.
- **Safe cancel.** Cancelling is one atomic `UPDATE ... WHERE status = 'PENDING'`, so two cancel
  requests at the same moment can't both succeed.
- **Thorough tests** (48) against a real database, including the error paths.
- **A simple Next.js page** so the service can be used and demoed without curl.

## Fee bug fix (Task 2)

The original function had four bugs:

1. `amount * 0.3` charged **30%** instead of 3%.
2. `fee == 2` **compared** instead of assigning, so the minimum was never applied.
3. `round(fee)` rounded to **whole dollars** (2.25 → 2) instead of cents.
4. It used **floats**, which can't store most cent values exactly. Fixed with `Decimal` and
   `ROUND_HALF_UP` (Python's `round()` uses banker's rounding: 4.515 → 4.51, not 4.52).

---

## Assumptions

- **Extra customer fields.** Customers also have `phone`, `national_id` and `address` to make the
  data realistic. Recipients have `phone` and an optional `address`, but no ID number, because
  only the sender is usually verified. `national_id` and `address` are **never returned by the
  API**. All sample data is fake.
- **Unknown customer on `POST /transfers` → 400**, because it's invalid input in the request body.
  On `GET /customers/{id}/transfers` an unknown customer → 404, because it's the resource in the URL.
- **Query (b)** counts only `PENDING` and `PAID` transfers. `FAILED` and `CANCELLED` moved no
  money and earned no fee. "This month" means the current calendar month in the database's time zone.
- **Query (c)** treats a customer as having "sent" a transfer if they have one in any status.
- The `status` filter is case-sensitive (`PENDING`, not `pending`).
- Amounts may have at most 2 decimal places. `10` and `1000` are allowed.
- No authentication. Out of scope for a first version (see below).

## Not finished / what I'd do next

- **Idempotency keys** on `POST /transfers`, so a retried request can't charge a customer twice.
- **Authentication and authorisation**, so customers can only see their own transfers.
- **Encrypt `national_id`** at rest and restrict who can read it (KYC data).
- **Database migrations** (e.g. Alembic) instead of a single `schema.sql`.
- **Pagination** on `GET /customers/{id}/transfers`.
- **Frontend:** a recipients endpoint so users pick recipients from a dropdown instead of typing
  IDs, sign-in, and frontend tests (e.g. Playwright).
- An **audit log** of every status change, and a way to move transfers to `PAID` / `FAILED`.
- Connection pooling, structured logging and rate limiting.
