import os, tempfile, uuid
os.environ.setdefault("TODO_DB", tempfile.mktemp(suffix=".db"))
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)


def test_dashboard_and_form_flow():
    title = f"web-todo-{uuid.uuid4().hex[:8]}"
    r = c.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert 'action="/web/todos"' in r.text and "Add a todo" in r.text

    r = c.post("/web/todos", data={"title": title, "priority": "high"},
               follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/"

    # visible on the dashboard and through the JSON API
    assert title in c.get("/").text
    todos = c.get("/todos", params={"q": title}).json()["todos"]
    assert len(todos) == 1 and todos[0]["priority"] == "high"
    tid = todos[0]["id"]

    # toggle via form, then filter shows it under done
    assert c.post(f"/web/todos/{tid}/toggle", follow_redirects=False).status_code == 303
    assert c.get(f"/todos/{tid}").json()["done"] is True
    assert title in c.get("/", params={"done": "true", "q": title}).text
    # filtered out of the list (title still echoes in the search box)
    assert "No todos match" in c.get("/", params={"done": "false", "q": title}).text

    # edit page + form
    assert title in c.get(f"/web/todos/{tid}/edit").text
    r = c.post(f"/web/todos/{tid}/edit",
               data={"title": title + "-edited", "priority": "low"},
               follow_redirects=False)
    assert r.status_code == 303
    got = c.get(f"/todos/{tid}").json()
    assert got["title"] == title + "-edited" and got["done"] is False

    # delete via form
    assert c.post(f"/web/todos/{tid}/delete", follow_redirects=False).status_code == 303
    assert c.get(f"/todos/{tid}").status_code == 404


def test_web_validation_and_escaping():
    assert c.post("/web/todos", data={"title": "   "}).status_code == 400
    assert c.post("/web/todos", data={"title": "x", "priority": "urgent"}).status_code == 400
    assert c.get("/web/todos/999999/edit").status_code == 404
    assert c.post("/web/todos/999999/toggle").status_code == 404

    payload = f"<script>alert('{uuid.uuid4().hex[:6]}')</script>"
    c.post("/web/todos", data={"title": payload}, follow_redirects=False)
    page = c.get("/", params={"q": "script"}).text
    assert payload not in page and "&lt;script&gt;" in page
