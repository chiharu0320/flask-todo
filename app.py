
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

DB_PATH = Path(__file__).resolve().parent / "todo.db"
PRIORITIES = ("高", "中", "低")


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0,
                priority TEXT NOT NULL DEFAULT '中'
            )
        """)

        # 以前作ったDBにも優先度の列を追加する
        columns = [
            row["name"]
            for row in conn.execute("PRAGMA table_info(todos)")
        ]

        if "priority" not in columns:
            conn.execute("""
                ALTER TABLE todos
                ADD COLUMN priority TEXT NOT NULL DEFAULT '中'
            """)


def get_status():
    status = request.values.get("status", "all")
    return status if status in ("all", "active", "done") else "all"


@app.route("/")
def home():
    status = get_status()

    with get_db() as conn:
        if status == "active":
            todos = conn.execute("""
                SELECT * FROM todos
                WHERE done = 0 ORDER BY id DESC
            """).fetchall()

        elif status == "done":
            todos = conn.execute("""
                SELECT * FROM todos
                WHERE done = 1 ORDER BY id DESC
            """).fetchall()

        else:
            todos = conn.execute("""
                SELECT * FROM todos
                ORDER BY id DESC
            """).fetchall()

    return render_template(
        "index.html",
        todos=todos,
        status=status
    )


@app.route("/add", methods=["POST"])
def add():
    task = request.form.get("task", "").strip()
    priority = request.form.get("priority", "中")

    if priority not in PRIORITIES:
        priority = "中"

    if task:
        with get_db() as conn:
            conn.execute("""
                INSERT INTO todos (task, priority)
                VALUES (?, ?)
            """, (task, priority))

    return redirect(url_for("home", status=get_status()))


@app.route("/toggle/<int:todo_id>", methods=["POST"])
def toggle(todo_id):
    with get_db() as conn:
        conn.execute("""
            UPDATE todos
            SET done = CASE WHEN done = 0 THEN 1 ELSE 0 END
            WHERE id = ?
        """, (todo_id,))

    return redirect(url_for("home", status=get_status()))


# STEP 3：編集機能（新しく追加）
@app.route("/edit/<int:todo_id>", methods=["POST"])
def edit(todo_id):
    task = request.form.get("task", "").strip()
    priority = request.form.get("priority", "中")

    if priority not in PRIORITIES:
        priority = "中"

    if task:
        with get_db() as conn:
            conn.execute("""
                UPDATE todos
                SET task = ?, priority = ?
                WHERE id = ?
            """, (task, priority, todo_id))

    return redirect(url_for("home", status=get_status()))


@app.route("/delete/<int:todo_id>", methods=["POST"])
def delete(todo_id):
    with get_db() as conn:
        conn.execute(
            "DELETE FROM todos WHERE id = ?",
            (todo_id,)
        )

    return redirect(url_for("home", status=get_status()))


init_db()
