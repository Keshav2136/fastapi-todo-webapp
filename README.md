# Todo — Web App + API (FastAPI)

Small Python 3.12 / FastAPI todo application, SQLite by default and
Postgres/Supabase via `DATABASE_URL` (no ORM; see below).
It is a full web application **and** a JSON REST API over the same database:

- **Web UI** (`app/web.py`): server-rendered dashboard with stats cards
  (total / open / done / high-priority open), an add-todo form,
  search + status filters, and per-todo toggle, edit and delete forms.
  Plain HTML forms with inline CSS — no JavaScript, no external assets,
  no template engine. All user content is HTML-escaped.
- **JSON API** (`app/main.py`): unchanged REST endpoints, validated with
  Pydantic, parameterized SQL throughout.

## Web pages
- `GET /` — dashboard (supports `?q=ship&done=true` filters)
- `POST /web/todos` — add from the form (303 redirect back to `/`)
- `GET /web/todos/{id}/edit` · `POST /web/todos/{id}/edit`
- `POST /web/todos/{id}/toggle` · `POST /web/todos/{id}/delete`

## JSON API
- `GET /healthz`
- `POST /todos` `{"title":"ship it","priority":"high"}` -> 201
- `GET /todos?done=true&q=ship&limit=50&offset=0`
- `GET /todos/{id}` / `PATCH /todos/{id}` / `DELETE /todos/{id}`

## Run
```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/ for the dashboard,
http://127.0.0.1:8000/docs for the API docs, or use the API directly:
```sh
curl -X POST localhost:8000/todos -H 'Content-Type: application/json' -d '{"title":"ship it"}'
```
SQLite path via `TODO_DB` env var (default `todos.db`), or set
`DATABASE_URL` for Postgres/Supabase (below).

## Test
```sh
.venv/bin/pip install -r requirements-dev.txt && .venv/bin/pytest -q
```
12 tests: JSON CRUD/filters, dashboard + form create/edit/toggle/
delete flow, validation, HTML escaping, plus `DATABASE_URL` parsing,
SQLite-to-Postgres SQL translation and the optional auth gate.
Tests are pinned to temp SQLite with auth off (`tests/conftest.py`),
so they pass with no Postgres server even if `DATABASE_URL` is set
in your shell -- and never touch that database.

## Postgres / Supabase (optional)

SQLite is the default and needs no server. Set `DATABASE_URL` to a
`postgresql://` URL to use Postgres instead (the `psycopg` driver in
`requirements.txt` is only imported then; see `.env.example`).
Tables are created automatically (`CREATE TABLE IF NOT EXISTS`) on
first use; there is no migration tool, so schema changes are manual.

Local Postgres via Docker (database only; the app runs on the host):
```sh
docker compose up -d db
DATABASE_URL=postgresql://app:devpassword@localhost:5433/todo .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Supabase: create a project, open **Connect** in the dashboard, copy
the **Transaction pooler** connection string, and use it as
`DATABASE_URL` (URL-encode the password if it has special characters):
```sh
DATABASE_URL='postgresql://postgres.<project-ref>:<password>@aws-<region>.pooler.supabase.com:6543/postgres?sslmode=require' .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Use the pooler (port 6543, transaction mode) rather than the direct
connection (port 5432, which needs IPv6 or a paid IPv4 add-on on many
networks); the session pooler on 5432 also works. The adapter disables psycopg prepared statements
(`prepare_threshold=None`), which transaction pooling
requires.
`DATABASE_URL` is a server-side secret: never ship it to a browser.
This app connects directly to Postgres as the table owner, so
Supabase Row Level Security does not protect these tables and the
anon/service API keys are not used -- keep the URL private.

## Optional auth (API key / JWT)

Off by default. Set `API_KEY` and/or `JWT_SECRET` to require auth on
everything except `GET /healthz`:
```sh
API_KEY=<choose-a-long-random-string> .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
curl -H 'X-API-Key: <key>' localhost:<port>/...
```
Browsers get a login form at `/auth/login` (paste the key/JWT; sets
an HttpOnly cookie). With `JWT_SECRET` set, `Authorization: Bearer
<jwt>` is accepted when the HS256 signature and `exp`/`nbf` check
out; optionally pin `JWT_AUDIENCE` / `JWT_ISSUER`. That covers
Supabase Auth tokens signed with the legacy JWT secret (audience
`authenticated`, issuer `https://<project-ref>.supabase.co/auth/v1`);
asymmetric signing keys (RS256/ES256) are not supported. This is a
starter-grade shared-key gate, not user accounts: no sign-up,
per-user identity or revocation. Serve over HTTPS in deployment.

## Honest limits
Starter-grade: optional shared-key/JWT gate only (no user accounts),
no CSRF tokens on the HTML forms, no migrations (tables auto-created).
Next: user auth, CI.
