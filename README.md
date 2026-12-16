# Todo API (FastAPI)

Small Python 3.12 / FastAPI REST API with SQLite (stdlib, no ORM).
Validation via Pydantic, parameterized SQL throughout.

## Endpoints
- `GET /healthz`
- `POST /todos` `{"title":"ship it","priority":"high"}` -> 201
- `GET /todos?done=true&q=ship&limit=50&offset=0`
- `GET /todos/{id}` / `PATCH /todos/{id}` / `DELETE /todos/{id}`

## Run
```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
curl -X POST localhost:8000/todos -H 'Content-Type: application/json' -d '{"title":"ship it"}'
```
Docs at http://127.0.0.1:8000/docs

## Test
```sh
.venv/bin/pip install -r requirements-dev.txt && .venv/bin/pytest -q
```

## Honest limits
Starter-grade: no auth, single-file SQLite, no migrations. Next: JWT auth, PostgreSQL, CI.
