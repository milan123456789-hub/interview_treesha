import sys
from datetime import datetime

import click
import requests
from tabulate import tabulate

API_BASE = "http://127.0.0.1:8000"

# little symbols to make the table output nicer
STATUS_SYMBOLS = {"pending": "○", "in_progress": "◑", "completed": "●"}

PRIORITY_COLORS = {
    "critical": "red", "high": "yellow",
    "medium": "cyan", "low": "green",
}


def api_url(path):
    return f"{API_BASE}{path}"


def handle_response(resp):
    if resp.status_code == 204:
        return None
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:
            detail = resp.text
        click.secho(f"Error ({resp.status_code}): {detail}", fg="red", err=True)
        sys.exit(1)
    return resp.json()


def format_date(dt_str):
    if not dt_str:
        return "—"
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return str(dt_str)


def api_request(method, path, **kwargs):
    try:
        return getattr(requests, method)(api_url(path), timeout=5, **kwargs)
    except requests.ConnectionError:
        click.secho("Cannot connect to API server. Is it running?", fg="red", err=True)
        sys.exit(1)


@click.group()
def cli():
    pass


@cli.command()
@click.option("--title", "-t", required=True, help="Task title")
@click.option("--description", "-d", default="", help="Description")
@click.option("--priority", "-p",
              type=click.Choice(["low", "medium", "high", "critical"], case_sensitive=False),
              default="medium", help="Priority level")
@click.option("--status", "-s",
              type=click.Choice(["pending", "in_progress", "completed"], case_sensitive=False),
              default="pending")
@click.option("--due", help="Due date in ISO format, e.g. 2026-03-15T18:00:00")
def add(title, description, priority, status, due):
    payload = {"title": title, "description": description,
               "priority": priority, "status": status}
    if due:
        payload["due_date"] = due

    resp = api_request("post", "/tasks/", json=payload)
    task = handle_response(resp)
    click.secho(f"Created task #{task['id']}: {task['title']}", fg="green")


@cli.command(name="list")
@click.option("--status", "-s",
              type=click.Choice(["pending", "in_progress", "completed"], case_sensitive=False))
@click.option("--priority", "-p",
              type=click.Choice(["low", "medium", "high", "critical"], case_sensitive=False))
@click.option("--search", "-q", default=None, help="Search title/description")
@click.option("--page", default=1, type=int)
@click.option("--per-page", default=20, type=int)
def list_tasks(status, priority, search, page, per_page):
    params = {"page": page, "per_page": per_page}
    if status:
        params["status"] = status
    if priority:
        params["priority"] = priority
    if search:
        params["search"] = search

    resp = api_request("get", "/tasks/", params=params)
    data = handle_response(resp)

    if not data["tasks"]:
        click.secho("No tasks found.", fg="yellow")
        return

    headers = ["ID", "Status", "Priority", "Title", "Due Date", "Created"]
    rows = []
    for t in data["tasks"]:
        sym = STATUS_SYMBOLS.get(t["status"], "?")
        rows.append([
            t["id"],
            f"{sym} {t['status']}",
            t["priority"].upper(),
            t["title"][:50],
            format_date(t.get("due_date")),
            format_date(t.get("created_at")),
        ])

    click.echo(tabulate(rows, headers=headers, tablefmt="simple_grid"))
    click.echo(f"\nPage {data['page']}/{data['total_pages']} ({data['total']} total)")


@cli.command()
@click.argument("task_id", type=int)
def show(task_id):
    resp = api_request("get", f"/tasks/{task_id}")
    task = handle_response(resp)

    color = PRIORITY_COLORS.get(task["priority"], "white")
    sym = STATUS_SYMBOLS.get(task["status"], "?")

    click.echo()
    click.secho(f"  Task #{task['id']}", bold=True)
    click.echo(f"  {'─' * 40}")
    click.echo(f"  Title:       {task['title']}")
    click.echo(f"  Description: {task['description'] or '—'}")
    click.echo(f"  Status:      {sym} {task['status']}")
    click.secho(f"  Priority:    {task['priority'].upper()}", fg=color)
    click.echo(f"  Created:     {format_date(task['created_at'])}")
    click.echo(f"  Updated:     {format_date(task['updated_at'])}")
    click.echo(f"  Due:         {format_date(task.get('due_date'))}")
    click.echo()


@cli.command()
@click.argument("task_id", type=int)
@click.option("--title", "-t", default=None)
@click.option("--description", "-d", default=None)
@click.option("--priority", "-p",
              type=click.Choice(["low", "medium", "high", "critical"], case_sensitive=False))
@click.option("--status", "-s",
              type=click.Choice(["pending", "in_progress", "completed"], case_sensitive=False))
@click.option("--due", default=None, help="Due date (ISO 8601)")
def update(task_id, title, description, priority, status, due):
    payload = {}
    if title is not None:
        payload["title"] = title
    if description is not None:
        payload["description"] = description
    if priority is not None:
        payload["priority"] = priority
    if status is not None:
        payload["status"] = status
    if due is not None:
        payload["due_date"] = due

    if not payload:
        click.secho("Nothing to update — pass at least one option.", fg="yellow")
        return

    resp = api_request("put", f"/tasks/{task_id}", json=payload)
    task = handle_response(resp)
    click.secho(f"Updated task #{task['id']}", fg="green")


@cli.command()
@click.argument("task_id", type=int)
def complete(task_id):
    resp = api_request("patch", f"/tasks/{task_id}/complete")
    task = handle_response(resp)
    click.secho(f"Task #{task['id']} marked complete", fg="green")


@cli.command()
@click.argument("task_id", type=int)
def incomplete(task_id):
    resp = api_request("patch", f"/tasks/{task_id}/incomplete")
    task = handle_response(resp)
    click.secho(f"Task #{task['id']} reverted to pending", fg="green")


@cli.command()
@click.argument("task_id", type=int)
@click.confirmation_option(prompt="Are you sure you want to delete this task?")
def delete(task_id):
    resp = api_request("delete", f"/tasks/{task_id}")
    handle_response(resp)
    click.secho(f"Deleted task #{task_id}", fg="green")


if __name__ == "__main__":
    cli()
