"""Todo web app + REST API - FastAPI. Showcase project.

SQLite by default; set DATABASE_URL to a postgresql:// URL (e.g. a
Supabase pooler string) to use Postgres instead -- see app.db and the
README. Server-rendered dashboard/forms live in app.web; the JSON API
below shares the same database. Optional API-key/JWT auth (off unless
API_KEY or JWT_SECRET is set) lives in app.auth.
"""
import os
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from app.auth import OptionalAuthMiddleware
from app.db import connect

DB = os.getenv("TODO_DB", "todos.db")  # legacy SQLite path default
app = FastAPI(title="Todo", version="1.2.0")
app.add_middleware(OptionalAuthMiddleware)

SCHEMA = """CREATE TABLE IF NOT EXISTS todos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL CHECK(length(trim(title)) BETWEEN 1 AND 200),
    done INTEGER NOT NULL DEFAULT 0,
    priority TEXT NOT NULL DEFAULT 'medium',
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"""

def db():
    return connect("TODO_DB", "todos.db", SCHEMA)

def now(): return datetime.now(timezone.utc).isoformat()
def row(r): return {**dict(r), "done": bool(r["done"])}

class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False
    priority: str = Field(default="medium", pattern="^(low|medium|high)$")

class TodoPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    done: bool | None = None
    priority: str | None = Field(default=None, pattern="^(low|medium|high)$")

@app.get("/healthz")
def healthz():
    with db() as c: c.execute("SELECT 1")
    return {"status": "ok"}

@app.post("/todos", status_code=201)
def create(t: TodoIn):
    title = t.title.strip()
    if not title: raise HTTPException(400, "title required")
    with db() as c:
        cur = c.execute("INSERT INTO todos(title,done,priority,created_at,updated_at) VALUES(?,?,?,?,?)",
                        (title, int(t.done), t.priority, now(), now()))
        r = c.execute("SELECT * FROM todos WHERE id=?", (cur.lastrowid,)).fetchone()
    return row(r)

@app.get("/todos")
def list_todos(done: bool | None = None, q: str | None = None,
               limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    sql, args = "SELECT * FROM todos WHERE 1=1", []
    if done is not None: sql += " AND done=?"; args.append(int(done))
    if q: sql += " AND title LIKE ?"; args.append(f"%{q}%")
    sql += " ORDER BY id DESC LIMIT ? OFFSET ?"; args += [limit, offset]
    with db() as c: rows = c.execute(sql, args).fetchall()
    return {"todos": [row(r) for r in rows]}

@app.get("/todos/{todo_id}")
def get(todo_id: int):
    with db() as c: r = c.execute("SELECT * FROM todos WHERE id=?", (todo_id,)).fetchone()
    if not r: raise HTTPException(404, "not found")
    return row(r)

@app.patch("/todos/{todo_id}")
def patch(todo_id: int, t: TodoPatch):
    fields = t.model_dump(exclude_unset=True)
    if not fields: raise HTTPException(400, "no fields")
    if "title" in fields:
        fields["title"] = fields["title"].strip()
        if not fields["title"]: raise HTTPException(400, "title required")
    if "done" in fields: fields["done"] = int(fields["done"])
    sets = ", ".join(f"{k}=?" for k in fields)
    with db() as c:
        cur = c.execute(f"UPDATE todos SET {sets}, updated_at=? WHERE id=?",
                        (*fields.values(), now(), todo_id))
        if cur.rowcount == 0: raise HTTPException(404, "not found")
        r = c.execute("SELECT * FROM todos WHERE id=?", (todo_id,)).fetchone()
    return row(r)

@app.delete("/todos/{todo_id}")
def delete(todo_id: int):
    with db() as c:
        cur = c.execute("DELETE FROM todos WHERE id=?", (todo_id,))
    if cur.rowcount == 0: raise HTTPException(404, "not found")
    return {"deleted": True}

# Server-rendered web UI (dashboard + HTML forms); JSON API above unchanged.
from app.web import create_web_router  # noqa: E402

app.include_router(create_web_router(db, now))
