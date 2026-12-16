import os, tempfile
os.environ["TODO_DB"] = tempfile.mktemp(suffix=".db")
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)

def test_crud_and_filters():
    assert c.get("/healthz").json() == {"status": "ok"}
    r = c.post("/todos", json={"title": " ship it ", "priority": "high"})
    assert r.status_code == 201 and r.json()["title"] == "ship it"
    tid = r.json()["id"]
    assert c.patch(f"/todos/{tid}", json={"done": True}).json()["done"] is True
    assert len(c.get("/todos", params={"done": True}).json()["todos"]) == 1
    assert len(c.get("/todos", params={"q": "ship"}).json()["todos"]) == 1
    assert c.post("/todos", json={"title": "x", "priority": "urgent"}).status_code == 422
    assert c.delete(f"/todos/{tid}").json() == {"deleted": True}
    assert c.get(f"/todos/{tid}").status_code == 404
