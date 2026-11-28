# TaskMate – Student Assignment & Deadline Tracker

TaskMate is a small, beginner-friendly web application for organizing coursework. Add assignments, group them by subject, track due dates and priorities, and see pending, completed, and overdue work at a glance. Assignment data is stored in a local SQLite database and remains available when the application is restarted.

## Problem statement

Students often track coursework across notebooks, messages, and calendars, making it easy to lose sight of a due date or forget which tasks are finished. TaskMate brings assignment details and deadline monitoring together in one simple dashboard.

## Objectives

- Keep academic assignments in one organized place.
- Make upcoming and overdue deadlines easy to identify.
- Support simple search, filtering, and assignment updates.
- Demonstrate a complete local Python and Flask application using SQLite.

## Features

- Dashboard cards for total, pending, completed, and overdue assignments.
- Add, edit, delete, complete, and reopen assignments.
- Subject, status, and priority filters, plus title search.
- Upcoming deadlines ordered from soonest to latest.
- Automatic overdue status based on the due date and completion state.
- Responsive layout for desktop and mobile browsers.
- Local SQLite storage; no login, API keys, or external services.

## Technologies used

- Python 3
- Flask
- SQLite
- HTML5, CSS3, and JavaScript
- Jinja2 templates (included with Flask)

## System requirements

- Python 3.9 or later
- `pip`
- A modern web browser
- Internet access is not needed to run the application. The selected display fonts use a system-font fallback when offline.

## Installation

Open a terminal in the project folder and create an environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the application dependency:

```powershell
pip install -r requirements.txt
```

## Run the application

```powershell
python app.py
```

Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/) in your browser. The database and assignments table are created automatically on startup. Stop the local server with `Ctrl+C`.

For local development only, set `FLASK_DEBUG=1` before running to enable Flask debug mode. Do not enable debug mode on a publicly reachable server.

## Folder structure

```text
TaskMate/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── assignments.html
│   ├── add_assignment.html
│   ├── edit_assignment.html
│   └── about.html
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── script.js
│   └── images/
└── taskmate.db  (created automatically)
```

## Database description

TaskMate creates `taskmate.db` in the project folder when it starts. The `assignments` table contains:

| Column | Description |
|---|---|
| `id` | Auto-incrementing primary key |
| `title` | Assignment title |
| `subject` | Subject name |
| `description` | Optional assignment notes |
| `due_date` | Due date in `YYYY-MM-DD` format |
| `priority` | `Low`, `Medium`, or `High` |
| `status` | `Pending` or `Completed` |
| `created_at` | Creation timestamp |

Database values are passed through parameterized SQLite queries. Overdue is calculated from a pending assignment's due date, rather than stored as a separate status.

## Screenshots

Add screenshots of the dashboard, assignment list, and assignment form here after running the application.

## Future enhancements

- Add optional calendar export and recurring assignments.
- Add course color labels and configurable reminders.
- Add automated tests and accessibility checks.
- Add optional CSV export and import.
