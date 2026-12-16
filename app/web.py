"""Server-rendered web UI for the Todo app.

Plain HTML forms + inline CSS only: no JavaScript, no external assets,
no template engine. The JSON API in ``app.main`` is unchanged; these
routes share the same database (SQLite by default, Postgres via
``DATABASE_URL``) through the ``db`` callable passed to
:func:`create_web_router`.
"""
import html

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

PRIORITIES = ("low", "medium", "high")

CSS = """
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;
background:#f4f6fb;color:#1c2333}header{background:#243b6b;color:#fff;padding:1.2rem 1rem}
.wrap{max-width:880px;margin:0 auto;padding:0 1rem}header h1{margin:0;font-size:1.5rem}
header p{margin:.25rem 0 0;opacity:.85}main{padding:1.25rem 0 3rem}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.75rem;margin-bottom:1rem}
.card{background:#fff;border:1px solid #dde3ef;border-radius:10px;padding:1rem}
.card b{display:block;font-size:1.6rem}.card span{color:#5a6577;font-size:.85rem}
section{background:#fff;border:1px solid #dde3ef;border-radius:10px;padding:1rem;margin-bottom:1rem}
h2{margin:.1rem 0 .8rem;font-size:1.05rem}form.row{display:flex;gap:.5rem;flex-wrap:wrap;align-items:end}
label{display:flex;flex-direction:column;gap:.25rem;font-size:.85rem;color:#5a6577}
label.grow{flex:1;min-width:200px}input,select{padding:.55rem .6rem;border:1px solid #c4ccdb;
border-radius:8px;font:inherit;background:#fff;color:#1c2333}
button,.btn{padding:.55rem 1rem;border:0;border-radius:8px;background:#243b6b;color:#fff;
font:inherit;cursor:pointer;text-decoration:none;display:inline-block}
button.secondary,.btn.secondary{background:#e7ecf5;color:#243b6b}
button.danger{background:#fdecec;color:#a11}table{width:100%;border-collapse:collapse}
th,td{text-align:left;padding:.55rem .4rem;border-bottom:1px solid #edf0f6;vertical-align:middle}
th{color:#5a6577;font-size:.8rem;text-transform:uppercase;letter-spacing:.04em}
.done-title{text-decoration:line-through;color:#8a94a6}
.badge{padding:.15rem .5rem;border-radius:99px;font-size:.75rem;font-weight:600}
.high{background:#fdecec;color:#a11}.medium{background:#fff4d6;color:#8a6100}.low{background:#e6f4ea;color:#1e6b34}
.actions{display:flex;gap:.35rem;flex-wrap:wrap}.actions form{margin:0}
.error{background:#fdecec;border:1px solid #f3b8b8;color:#8a1414;border-radius:10px;padding:.8rem 1rem;margin-bottom:1rem}
.empty{color:#5a6577;padding:1rem 0}footer{color:#5a6577;font-size:.85rem;padding-bottom:2rem}
a{color:#243b6b}
"""


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def page(title: str, body: str) -> HTMLResponse:
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · Todo</title><style>{CSS}</style></head>
<body><header><div class="wrap"><h1>Todo</h1>
<p>Server-rendered dashboard · JSON API at <a style="color:#cfe0ff" href="/docs">/docs</a></p>
</div></header><main class="wrap">{body}</main>
<footer class="wrap">FastAPI + SQLite/Postgres · HTML forms, no JavaScript</footer></body></html>"""
    return HTMLResponse(doc)


def error_page(message: str, status: int = 400) -> HTMLResponse:
    body = (f'<div class="error">{esc(message)}</div>'
            '<p><a class="btn secondary" href="/">Back to dashboard</a></p>')
    resp = page("Error", body)
    resp.status_code = status
    return resp


def priority_options(selected: str = "medium") -> str:
    return "".join(
        f'<option value="{p}"{" selected" if p == selected else ""}>{p}</option>'
        for p in PRIORITIES
    )


def create_web_router(db, now) -> APIRouter:
    router = APIRouter(tags=["web"])

    @router.get("/", response_class=HTMLResponse)
    def dashboard(request: Request, q: str = "", done: str = ""):
        sql, args = "SELECT * FROM todos WHERE 1=1", []
        if done in ("true", "false"):
            sql += " AND done=?"
            args.append(1 if done == "true" else 0)
        if q.strip():
            sql += " AND title LIKE ?"
            args.append(f"%{q.strip()}%")
        sql += " ORDER BY done, id DESC"
        with db() as c:
            stats = c.execute(
                """SELECT COUNT(*) total,
                          COALESCE(SUM(done),0) done_count,
                          COALESCE(SUM(CASE WHEN done=0 AND priority='high'
                                            THEN 1 ELSE 0 END),0) high_open
                   FROM todos"""
            ).fetchone()
            rows = c.execute(sql, args).fetchall()

        cards = f"""<div class="cards">
          <div class="card"><b>{stats['total']}</b><span>total todos</span></div>
          <div class="card"><b>{stats['total'] - stats['done_count']}</b><span>open</span></div>
          <div class="card"><b>{stats['done_count']}</b><span>done</span></div>
          <div class="card"><b>{stats['high_open']}</b><span>high priority, open</span></div>
        </div>"""

        add_form = f"""<section><h2>Add a todo</h2>
        <form class="row" method="post" action="/web/todos">
          <label class="grow">Title
            <input name="title" required maxlength="200" placeholder="Ship it"></label>
          <label>Priority<select name="priority">{priority_options()}</select></label>
          <button type="submit">Add todo</button>
        </form></section>"""

        done_options = "".join(
            f'<option value="{v}"{" selected" if done == v else ""}>{label}</option>'
            for v, label in (("", "all"), ("false", "open"), ("true", "done"))
        )
        filter_form = f"""<section><h2>Find todos</h2>
        <form class="row" method="get" action="/">
          <label class="grow">Search
            <input name="q" value="{esc(q)}" placeholder="title contains…"></label>
          <label>Status<select name="done">{done_options}</select></label>
          <button type="submit">Filter</button>
          <a class="btn secondary" href="/">Clear</a>
        </form></section>"""

        if rows:
            trs = []
            for r in rows:
                is_done = bool(r["done"])
                title_cls = ' class="done-title"' if is_done else ""
                toggle_label = "Reopen" if is_done else "Mark done"
                trs.append(f"""<tr>
                  <td{title_cls}>{esc(r['title'])}</td>
                  <td><span class="badge {esc(r['priority'])}">{esc(r['priority'])}</span></td>
                  <td>{'done' if is_done else 'open'}</td>
                  <td><div class="actions">
                    <form method="post" action="/web/todos/{r['id']}/toggle">
                      <button class="secondary" type="submit">{toggle_label}</button></form>
                    <a class="btn secondary" href="/web/todos/{r['id']}/edit">Edit</a>
                    <form method="post" action="/web/todos/{r['id']}/delete">
                      <button class="danger" type="submit">Delete</button></form>
                  </div></td></tr>""")
            listing = ("<section><h2>Todos</h2><table><thead><tr><th>Title</th>"
                       "<th>Priority</th><th>Status</th><th>Actions</th></tr></thead>"
                       f"<tbody>{''.join(trs)}</tbody></table></section>")
        else:
            listing = ('<section><h2>Todos</h2><p class="empty">No todos match. '
                       'Add one above.</p></section>')

        return page("Dashboard", cards + add_form + filter_form + listing)

    @router.post("/web/todos")
    def create_from_form(title: str = Form(...), priority: str = Form("medium")):
        title = title.strip()
        if not title or len(title) > 200:
            return error_page("Title is required (max 200 characters).")
        if priority not in PRIORITIES:
            return error_page("Priority must be low, medium or high.")
        with db() as c:
            c.execute(
                "INSERT INTO todos(title,done,priority,created_at,updated_at)"
                " VALUES(?,?,?,?,?)",
                (title, 0, priority, now(), now()),
            )
        return RedirectResponse("/", status_code=303)

    @router.get("/web/todos/{todo_id}/edit", response_class=HTMLResponse)
    def edit_form(todo_id: int):
        with db() as c:
            r = c.execute("SELECT * FROM todos WHERE id=?", (todo_id,)).fetchone()
        if not r:
            return error_page("Todo not found.", 404)
        checked = " checked" if r["done"] else ""
        body = f"""<section><h2>Edit todo #{r['id']}</h2>
        <form class="row" method="post" action="/web/todos/{r['id']}/edit">
          <label class="grow">Title
            <input name="title" required maxlength="200" value="{esc(r['title'])}"></label>
          <label>Priority<select name="priority">{priority_options(r['priority'])}</select></label>
          <label>Done<input type="checkbox" name="done" value="true"{checked}></label>
          <button type="submit">Save</button>
          <a class="btn secondary" href="/">Cancel</a>
        </form></section>"""
        return page("Edit todo", body)

    @router.post("/web/todos/{todo_id}/edit")
    def edit_from_form(todo_id: int, title: str = Form(...),
                       priority: str = Form("medium"), done: str = Form("")):
        title = title.strip()
        if not title or len(title) > 200:
            return error_page("Title is required (max 200 characters).")
        if priority not in PRIORITIES:
            return error_page("Priority must be low, medium or high.")
        with db() as c:
            cur = c.execute(
                "UPDATE todos SET title=?, priority=?, done=?, updated_at=? WHERE id=?",
                (title, priority, 1 if done == "true" else 0, now(), todo_id),
            )
        if cur.rowcount == 0:
            return error_page("Todo not found.", 404)
        return RedirectResponse("/", status_code=303)

    @router.post("/web/todos/{todo_id}/toggle")
    def toggle(todo_id: int):
        with db() as c:
            cur = c.execute(
                "UPDATE todos SET done=1-done, updated_at=? WHERE id=?",
                (now(), todo_id),
            )
        if cur.rowcount == 0:
            return error_page("Todo not found.", 404)
        return RedirectResponse("/", status_code=303)

    @router.post("/web/todos/{todo_id}/delete")
    def delete_from_form(todo_id: int):
        with db() as c:
            cur = c.execute("DELETE FROM todos WHERE id=?", (todo_id,))
        if cur.rowcount == 0:
            return error_page("Todo not found.", 404)
        return RedirectResponse("/", status_code=303)

    return router
