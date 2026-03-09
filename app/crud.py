from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models import Task, TaskStatus, TaskPriority
from app.schemas import TaskCreate, TaskUpdate


def create_task(db: Session, task_data: TaskCreate) -> Task:
    task = Task(
        title=task_data.title,
        description=task_data.description or "",
        status=task_data.status,
        priority=task_data.priority,
        due_date=task_data.due_date,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_task(db: Session, task_id: int):
    return db.query(Task).filter(Task.id == task_id).first()


def get_tasks(db: Session, *, status=None, priority=None, search=None,
              page: int = 1, per_page: int = 20) -> dict:
    query = db.query(Task)

    if status is not None:
        query = query.filter(Task.status == status)
    if priority is not None:
        query = query.filter(Task.priority == priority)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (Task.title.ilike(pattern)) | (Task.description.ilike(pattern))
        )

    total = query.count()
    query = query.order_by(Task.created_at.desc())

    offset = (page - 1) * per_page
    tasks = query.offset(offset).limit(per_page).all()
    total_pages = max(1, (total + per_page - 1) // per_page)

    return {
        "tasks": tasks,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
    }


def update_task(db: Session, task_id: int, task_data: TaskUpdate):
    task = get_task(db, task_id)
    if not task:
        return None

    update_fields = task_data.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        setattr(task, field, value)

    task.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(task)
    return task


def mark_task_complete(db: Session, task_id: int):
    task = get_task(db, task_id)
    if not task:
        return None
    task.status = TaskStatus.COMPLETED
    task.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(task)
    return task


def mark_task_incomplete(db: Session, task_id: int):
    task = get_task(db, task_id)
    if not task:
        return None
    task.status = TaskStatus.PENDING
    task.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task_id: int) -> bool:
    task = get_task(db, task_id)
    if not task:
        return False
    db.delete(task)
    db.commit()
    return True
