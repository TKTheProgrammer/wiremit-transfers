# Wiremit Transfers Service

The first version of a transfers service: customers send USD to their saved
recipients. Wiremit charges 3% of the amount (minimum USD 2.00), and amounts
must be between USD 10 and USD 1,000.

Built with Python 3.12, FastAPI and PostgreSQL 16, run with Docker Compose.

## Start the service

You need Docker Desktop and Git.

```bash
git clone https://github.com/TKTheProgrammer/wiremit-transfers.git
cd wiremit-transfers
cp .env.example .env        # Windows PowerShell: copy .env.example .env
docker compose up --build -d
```

This starts PostgreSQL, loads `db/schema.sql` and `db/seed.sql`, then starts the API.

- Health check: http://127.0.0.1:8000/health
- Interactive API docs: http://127.0.0.1:8000/docs

To start again with fresh sample data: `docker compose down -v`, then `docker compose up -d`.

## Run the SQL queries

```bash
docker compose exec db psql -U wiremit -d wiremit -f /queries.sql
```

## Run the tests

The tests need the database running (`docker compose up -d`). They create
their own `wiremit_test` database, so they never touch the main data.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt       # Windows: .venv\Scripts\pip ...
.venv/bin/python -m pytest -v                   # Windows: .venv\Scripts\python ...
```

28 tests cover the fee calculation and all five endpoints. GitHub Actions
runs them on every push (`.github/workflows/tests.yml`).

## API

| Endpoint | What it does |
|---|---|
| `GET /health` | `{"status": "ok"}`, or 503 if the database can't be reached |
| `POST /transfers` | Creates a PENDING transfer and returns it with 201. Returns 400 for invalid input |
| `GET /transfers/{id}` | Returns one transfer, or 404 |
| `PATCH /transfers/{id}/cancel` | Cancels a PENDING transfer. 409 if it isn't PENDING, 404 if it doesn't exist |
| `GET /customers/{id}/transfers` | A customer's transfers, newest first. Optional `?status=` filter |

Example:

```bash
curl -X POST http://127.0.0.1:8000/transfers \
  -H "Content-Type: application/json" \
  -d '{"customerId": 1, "recipientId": 1, "amount": 100}'
```

## Project layout

```
app/       fees.py (fee calculation), db.py (connection), main.py (API)
db/        schema.sql, seed.sql, queries.sql
tests/     test_fees.py, test_api.py, conftest.py (test database setup)
```

## The fee bug (Task 2)

The original function had four problems: it used 0.3 (30%) instead of 0.03,
`fee == 2` compared instead of assigning, `round()` dropped the cents, and it
used floats for money. The fix uses `Decimal`, rounds half up to the cent,
and applies the minimum with `max()`.

## Where I chose to focus, and why

I focused on the **backend**: the API, its validation and its tests. Python and
REST APIs are what I'm most comfortable with, and in a payments service the
backend is where mistakes cost real money, so I wanted that part to be solid.

In practice that meant:

- Checking every input and returning a clear message, with the right status
  code for each case: 400 for invalid input, 404 when something doesn't exist,
  and 409 when a transfer can't be cancelled.
- Putting the same rules in the database as well, so bad data can't get in even
  if the API has a bug.
- Writing 28 automated tests, including the edge cases: amounts one cent outside
  the limits, another customer's recipient, and cancelling the same transfer twice.

I kept the Docker and CI setup simple but complete, and I didn't build the
optional web page (see "What I would do next").

## Decisions

- **Money is exact.** `NUMERIC(10, 2)` in the database and `Decimal` in Python, never floats. The API returns amounts as strings, such as `"103.00"`, so no precision is lost in JSON.
- **The database enforces the rules too.** `CHECK` constraints cover the amount range, statuses and `total = amount + fee`. A two-column foreign key makes it impossible to save a transfer to another customer's recipient, even if the API has a bug.
- **Cancelling is one statement.** `UPDATE ... WHERE id = ? AND status = 'PENDING'` checks and changes the status together, so a transfer can't be cancelled after something else has marked it PAID.
- **Fee and total are stored**, so old transfers keep the fee the customer actually paid if the rate changes.
- **Invalid input returns 400**, as the brief asks, instead of FastAPI's default 422.
- **Plain SQL with parameters (`%s`)**, no ORM, to keep the queries visible and safe from SQL injection.

## Assumptions

- Amounts can have at most 2 decimal places. 10 and 1,000 are allowed.
- Fees round half up to the nearest cent (2.265 → 2.27).
- Query (b) counts only PENDING and PAID transfers, and "this month" starts at midnight in Harare.
- Query (c): any transfer counts as "sent", whatever its status.
- An unknown customer on `POST /transfers` is invalid input, so it returns 400. On `GET /customers/{id}/transfers` it returns 404, and a customer with no transfers gets `[]`.
- Sample data dates are relative to when it's loaded, so the queries always have results.

## What I would do next

1. **Idempotency keys on `POST /transfers`.** If a customer's phone loses signal
   and the app retries, the same transfer could be created twice. The client
   would send a unique key with each request, and the API would refuse to create
   a second transfer with the same key.
2. **Authentication.** Right now anyone can create or view any customer's
   transfers. Each request should prove who the customer is, and they should
   only see their own transfers.
3. **A connection pool.** The API opens a new database connection for every
   request, which is fine for a demo but slow under real traffic.
4. **Pagination** on the customer transfers list, so a customer with thousands
   of transfers doesn't get them all at once.
5. **A small React + Vite page** to create, view and cancel transfers using this API.

## Not finished

Everything in Tasks 1 to 4 is done. The optional web page was not built.