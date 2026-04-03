"""
app.py — Main Flask application for the To-Do List.

Defines all routes for CRUD operations:
  - GET  /            → List all tasks (incomplete first, then completed)
  - POST /add         → Create a new task
  - POST /toggle/<id> → Toggle a task's complete/incomplete status
  - POST /delete/<id> → Permanently delete a task
  - GET  /edit/<id>   → Show the edit form for a task
  - POST /edit/<id>   → Save edits to a task

Also configures the SQLite database and initialises the schema on first run.
"""

import os
from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, Task

# ---------------------------------------------------------------------------
# App factory & configuration
# ---------------------------------------------------------------------------
app = Flask(__name__)

# Database file is stored next to app.py
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "todo.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "flask-todo-secret-key-change-in-production"

# Bind SQLAlchemy to this app
db.init_app(app)

# Create tables if they don't already exist
with app.app_context():
    db.create_all()

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/")
def index():
    """Home page — shows all tasks, incomplete on top, completed below."""
    incomplete_tasks = (
        Task.query.filter_by(is_complete=False)
        .order_by(Task.created_at.desc())
        .all()
    )
    completed_tasks = (
        Task.query.filter_by(is_complete=True)
        .order_by(Task.created_at.desc())
        .all()
    )
    return render_template(
        "index.html",
        incomplete_tasks=incomplete_tasks,
        completed_tasks=completed_tasks,
    )


@app.route("/add", methods=["POST"])
def add_task():
    """Create a new task from the form submission."""
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()

    if not title:
        flash("Title is required!", "error")
        return redirect(url_for("index"))

    new_task = Task(title=title, description=description or None)
    db.session.add(new_task)
    db.session.commit()

    flash("Task added successfully!", "success")
    return redirect(url_for("index"))


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle_task(task_id):
    """Toggle the completion status of a task."""
    task = Task.query.get_or_404(task_id)
    task.is_complete = not task.is_complete
    db.session.commit()

    status = "completed" if task.is_complete else "marked incomplete"
    flash(f"Task '{task.title}' {status}!", "success")
    return redirect(url_for("index"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    """Permanently remove a task."""
    task = Task.query.get_or_404(task_id)
    title = task.title
    db.session.delete(task)
    db.session.commit()

    flash(f"Task '{title}' deleted!", "success")
    return redirect(url_for("index"))


@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):
    """Show an edit form (GET) or save edits (POST) for a task."""
    task = Task.query.get_or_404(task_id)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        if not title:
            flash("Title is required!", "error")
            return redirect(url_for("edit_task", task_id=task_id))

        task.title = title
        task.description = description or None
        db.session.commit()

        flash(f"Task '{task.title}' updated!", "success")
        return redirect(url_for("index"))

    return render_template("edit.html", task=task)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True, port=5000)
