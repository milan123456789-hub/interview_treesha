"""
API tests — uses a separate test DB so we don't mess up real data.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

# separate test database
engine = create_engine("sqlite:///./test_tasks.db", connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _get_test_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _get_test_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def make_task(**kwargs):
    defaults = {"title": "Test Task", "description": "just a test",
                "priority": "medium", "status": "pending"}
    defaults.update(kwargs)
    resp = client.post("/tasks/", json=defaults)
    assert resp.status_code == 201
    return resp.json()


# ── health check ──

def test_root():
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


# ── create ──

def test_create_minimal():
    resp = client.post("/tasks/", json={"title": "Buy milk"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Buy milk"
    assert data["status"] == "pending"
    assert data["priority"] == "medium"


def test_create_full():
    resp = client.post("/tasks/", json={
        "title": "Deploy app",
        "description": "Deploy v2.0 to production",
        "priority": "critical",
        "status": "in_progress",
        "due_date": "2026-03-15T18:00:00Z",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["priority"] == "critical"
    assert data["status"] == "in_progress"


def test_create_empty_title():
    resp = client.post("/tasks/", json={"title": ""})
    assert resp.status_code == 422


def test_create_no_title():
    resp = client.post("/tasks/", json={"description": "oops"})
    assert resp.status_code == 422


def test_create_bad_priority():
    resp = client.post("/tasks/", json={"title": "X", "priority": "urgent"})
    assert resp.status_code == 422


# get single

def test_get_task():
    task = make_task(title="Find me")
    resp = client.get(f"/tasks/{task['id']}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "Find me"


def test_get_404():
    assert client.get("/tasks/9999").status_code == 404


#list filter

def test_list_empty():
    data = client.get("/tasks/").json()
    assert data["tasks"] == []
    assert data["total"] == 0


def test_list_multiple():
    for i in range(3):
        make_task(title=f"Task {i}")
    data = client.get("/tasks/").json()
    assert data["total"] == 3


def test_filter_status():
    make_task(title="Pending one", status="pending")
    make_task(title="Done one", status="completed")
    data = client.get("/tasks/", params={"status": "completed"}).json()
    assert data["total"] == 1
    assert data["tasks"][0]["title"] == "Done one"


def test_filter_priority():
    make_task(priority="low")
    make_task(priority="critical")
    data = client.get("/tasks/", params={"priority": "critical"}).json()
    assert data["total"] == 1


def test_search():
    make_task(title="Buy groceries")
    make_task(title="Read book")
    data = client.get("/tasks/", params={"search": "grocer"}).json()
    assert data["total"] == 1
    assert data["tasks"][0]["title"] == "Buy groceries"


def test_pagination():
    for i in range(5):
        make_task(title=f"Task {i}")
    data = client.get("/tasks/", params={"page": 1, "per_page": 2}).json()
    assert len(data["tasks"]) == 2
    assert data["total"] == 5
    assert data["total_pages"] == 3


# update

def test_update_title():
    task = make_task(title="Old")
    resp = client.put(f"/tasks/{task['id']}", json={"title": "New"})
    assert resp.status_code == 200
    assert resp.json()["title"] == "New"


def test_update_preserves_fields():
    task = make_task(title="Original", priority="low")
    data = client.put(f"/tasks/{task['id']}", json={"priority": "high"}).json()
    assert data["title"] == "Original"
    assert data["priority"] == "high"


def test_update_404():
    assert client.put("/tasks/9999", json={"title": "nope"}).status_code == 404


# complete / incomplete

def test_mark_complete():
    task = make_task()
    resp = client.patch(f"/tasks/{task['id']}/complete")
    assert resp.json()["status"] == "completed"


def test_mark_incomplete():
    task = make_task(status="completed")
    resp = client.patch(f"/tasks/{task['id']}/incomplete")
    assert resp.json()["status"] == "pending"


def test_complete_404():
    assert client.patch("/tasks/9999/complete").status_code == 404


# delete

def test_delete():
    task = make_task()
    assert client.delete(f"/tasks/{task['id']}").status_code == 204
    assert client.get(f"/tasks/{task['id']}").status_code == 404


def test_delete_404():
    assert client.delete("/tasks/9999").status_code == 404
