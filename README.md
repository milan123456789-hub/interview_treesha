# Task Management API + CLI

A task management system with a REST API (FastAPI) and a CLI tool (Click).
Data is stored in SQLite so it persists between restarts without needing any external DB setup.

## Quick Start

```bash
# set up a virtualenv (optional but recommended)
python -m venv venv
source venv/bin/activate

pip install -r requirements.txt

# start the server
uvicorn app.main:app --reload
```

API is now at http://127.0.0.1:8000 — Swagger docs at `/docs`.

## Project Layout

```
app/
  database.py  — SQLAlchemy engine + session setup
  models.py    — Task model, status/priority enums
  schemas.py   — Pydantic request/response models
  crud.py      — DB operations (create, get, list, update, delete)
  routes.py    — FastAPI route handlers
  main.py      — app entry point
cli/
  main.py      — Click CLI that talks to the API
tests/
  test_api.py  — pytest tests for all endpoints
```

## API Endpoints

| Method | Endpoint | What it does |
|--------|----------|-------------|
| POST | `/tasks/` | Create a task |
| GET | `/tasks/` | List/filter tasks |
| GET | `/tasks/{id}` | Get one task |
| PUT | `/tasks/{id}` | Update a task |
| PATCH | `/tasks/{id}/complete` | Mark complete |
| PATCH | `/tasks/{id}/incomplete` | Mark incomplete |
| DELETE | `/tasks/{id}` | Delete a task |

### Filtering (GET /tasks/)

You can pass these query params:
- `status` — `pending`, `in_progress`, or `completed`
- `priority` — `low`, `medium`, `high`, or `critical`
- `search` — searches title and description
- `page`, `per_page` — for pagination

### Task Fields

- `title` (string, required, 1-200 chars)
- `description` (string, optional)
- `status` — pending / in_progress / completed (default: pending)
- `priority` — low / medium / high / critical (default: medium)
- `due_date` — ISO 8601 datetime, optional
- `created_at`, `updated_at` — managed automatically

### Example curl

```bash
# create
curl -X POST http://127.0.0.1:8000/tasks/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy groceries", "priority": "high"}'

# list completed tasks
curl http://127.0.0.1:8000/tasks/?status=completed

# mark complete
curl -X PATCH http://127.0.0.1:8000/tasks/1/complete
```

## CLI Usage

The CLI needs the API server to be running first.

```bash
# add a task
python -m cli.main add -t "Write tests" -p high

# list everything
python -m cli.main list

# filter by status
python -m cli.main list --status completed

# show details
python -m cli.main show 1

# update
python -m cli.main update 1 --title "Write more tests" --priority critical

# complete / revert
python -m cli.main complete 1
python -m cli.main incomplete 1

# delete (will ask for confirmation)
python -m cli.main delete 1
```

## Running Tests

```bash
python -m pytest tests/ -v
```

## Assumptions

- Using SQLite for simplicity — `tasks.db` gets created automatically in project root
- No auth — wasn't in the requirements, would add JWT/OAuth2 for production
- CLI talks to the API over HTTP rather than touching the DB directly, so all validation stays in one place
- Timestamps are UTC
- "Mark incomplete" sets status back to `pending`
- Due dates are informational only (no automated reminders)
