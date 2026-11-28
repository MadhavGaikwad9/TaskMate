"""TaskMate: a lightweight assignment and deadline tracker."""

import os
import sqlite3
from datetime import date, datetime

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for


PRIORITIES = ("Low", "Medium", "High")
STATUSES = ("Pending", "Completed")


def create_app(test_config=None):
    """Create the Flask application and initialize its SQLite database."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("TASKMATE_SECRET_KEY", "taskmate-local-development-key"),
        DATABASE=os.path.join(app.root_path, "taskmate.db"),
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_error=None):
        database = g.pop("db", None)
        if database is not None:
            database.close()

    def initialize_database():
        database = get_db()
        database.execute(
            """
            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL CHECK(length(trim(title)) > 0),
                subject TEXT NOT NULL CHECK(length(trim(subject)) > 0),
                description TEXT NOT NULL DEFAULT '',
                due_date TEXT NOT NULL,
                priority TEXT NOT NULL CHECK(priority IN ('Low', 'Medium', 'High')),
                status TEXT NOT NULL DEFAULT 'Pending'
                    CHECK(status IN ('Pending', 'Completed')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        database.commit()

    with app.app_context():
        initialize_database()

    def get_assignment(assignment_id):
        assignment = get_db().execute(
            "SELECT * FROM assignments WHERE id = ?", (assignment_id,)
        ).fetchone()
        if assignment is None:
            abort(404)
        return assignment

    def with_display_status(assignments):
        today = date.today().isoformat()
        results = []
        for assignment in assignments:
            item = dict(assignment)
            item["display_status"] = (
                "Completed"
                if item["status"] == "Completed"
                else "Overdue"
                if item["due_date"] < today
                else "Pending"
            )
            results.append(item)
        return results

    def validate_form():
        title = request.form.get("title", "").strip()
        subject = request.form.get("subject", "").strip()
        description = request.form.get("description", "").strip()
        due_date = request.form.get("due_date", "").strip()
        priority = request.form.get("priority", "").strip()

        if not title or not subject or not due_date or not priority:
            return None, "Please complete all required fields."
        if len(title) > 120 or len(subject) > 80:
            return None, "Title must be 120 characters or fewer and subject 80 or fewer."
        try:
            datetime.strptime(due_date, "%Y-%m-%d")
        except ValueError:
            return None, "Enter a valid due date."
        if priority not in PRIORITIES:
            return None, "Choose a valid priority."

        return {
            "title": title,
            "subject": subject,
            "description": description,
            "due_date": due_date,
            "priority": priority,
        }, None

    @app.route("/")
    def index():
        database = get_db()
        today = date.today().isoformat()
        counts = database.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'Pending' AND due_date >= ? THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed,
                SUM(CASE WHEN status = 'Pending' AND due_date < ? THEN 1 ELSE 0 END) AS overdue
            FROM assignments
            """,
            (today, today),
        ).fetchone()
        upcoming = database.execute(
            """
            SELECT * FROM assignments
            WHERE status = 'Pending' AND due_date >= ?
            ORDER BY due_date ASC, id ASC
            LIMIT 5
            """,
            (today,),
        ).fetchall()
        return render_template(
            "index.html",
            counts={key: counts[key] or 0 for key in ("total", "pending", "completed", "overdue")},
            upcoming=with_display_status(upcoming),
        )

    @app.route("/assignments")
    def assignments():
        database = get_db()
        search = request.args.get("q", "").strip()
        subject = request.args.get("subject", "").strip()
        status = request.args.get("status", "").strip()
        priority = request.args.get("priority", "").strip()
        today = date.today().isoformat()
        conditions = []
        parameters = []

        if search:
            conditions.append("title LIKE ?")
            parameters.append(f"%{search}%")
        if subject:
            conditions.append("subject = ?")
            parameters.append(subject)
        if status == "Completed":
            conditions.append("status = 'Completed'")
        elif status == "Pending":
            conditions.append("status = 'Pending' AND due_date >= ?")
            parameters.append(today)
        elif status == "Overdue":
            conditions.append("status = 'Pending' AND due_date < ?")
            parameters.append(today)
        if priority in PRIORITIES:
            conditions.append("priority = ?")
            parameters.append(priority)

        query = "SELECT * FROM assignments"
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY CASE WHEN status = 'Completed' THEN 1 ELSE 0 END, due_date ASC, id ASC"
        rows = database.execute(query, parameters).fetchall()
        subjects = database.execute(
            "SELECT DISTINCT subject FROM assignments ORDER BY subject COLLATE NOCASE"
        ).fetchall()
        return render_template(
            "assignments.html",
            assignments=with_display_status(rows),
            subjects=[row["subject"] for row in subjects],
            filters={"q": search, "subject": subject, "status": status, "priority": priority},
            priorities=PRIORITIES,
        )

    @app.route("/assignments/add", methods=("GET", "POST"))
    def add_assignment():
        if request.method == "POST":
            values, error = validate_form()
            if error:
                flash(error, "error")
            else:
                database = get_db()
                database.execute(
                    """
                    INSERT INTO assignments (title, subject, description, due_date, priority)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        values["title"],
                        values["subject"],
                        values["description"],
                        values["due_date"],
                        values["priority"],
                    ),
                )
                database.commit()
                flash("Assignment added successfully.", "success")
                return redirect(url_for("assignments"))
        return render_template("add_assignment.html", priorities=PRIORITIES)

    @app.route("/assignments/<int:assignment_id>/edit", methods=("GET", "POST"))
    def edit_assignment(assignment_id):
        assignment = get_assignment(assignment_id)
        if request.method == "POST":
            values, error = validate_form()
            if error:
                flash(error, "error")
                return render_template(
                    "edit_assignment.html",
                    assignment={**dict(assignment), **request.form},
                    priorities=PRIORITIES,
                )
            database = get_db()
            database.execute(
                """
                UPDATE assignments
                SET title = ?, subject = ?, description = ?, due_date = ?, priority = ?
                WHERE id = ?
                """,
                (
                    values["title"],
                    values["subject"],
                    values["description"],
                    values["due_date"],
                    values["priority"],
                    assignment_id,
                ),
            )
            database.commit()
            flash("Assignment updated successfully.", "success")
            return redirect(url_for("assignments"))
        return render_template(
            "edit_assignment.html", assignment=assignment, priorities=PRIORITIES
        )

    @app.route("/assignments/<int:assignment_id>/status", methods=("POST",))
    def update_status(assignment_id):
        assignment = get_assignment(assignment_id)
        status = request.form.get("status", "")
        if status not in STATUSES:
            flash("Choose a valid assignment status.", "error")
        else:
            get_db().execute(
                "UPDATE assignments SET status = ? WHERE id = ?",
                (status, assignment_id),
            )
            get_db().commit()
            flash(
                "Assignment marked as completed."
                if status == "Completed"
                else "Assignment marked as pending.",
                "success",
            )
        return redirect(url_for("assignments"))

    @app.route("/assignments/<int:assignment_id>/delete", methods=("POST",))
    def delete_assignment(assignment_id):
        get_assignment(assignment_id)
        get_db().execute("DELETE FROM assignments WHERE id = ?", (assignment_id,))
        get_db().commit()
        flash("Assignment deleted.", "success")
        return redirect(url_for("assignments"))

    @app.route("/about")
    def about():
        return render_template("about.html")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
