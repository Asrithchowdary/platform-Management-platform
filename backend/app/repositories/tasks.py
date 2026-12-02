from datetime import datetime, timezone

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.task import Task, TaskPriority, TaskStatus


def get(db: Session, task_id: int) -> Task | None:
    return db.scalar(
        select(Task)
        .options(joinedload(Task.assignee), joinedload(Task.creator))
        .where(Task.id == task_id)
    )


def list_for_project(
    db: Session,
    project_id: int,
    *,
    search: str | None = None,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "created_at",
    order: str = "desc",
) -> tuple[list[Task], int]:
    filters = [Task.project_id == project_id]
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))
    if status is not None:
        filters.append(Task.status == status)
    if priority is not None:
        filters.append(Task.priority == priority)
    if assignee_id is not None:
        filters.append(Task.assignee_id == assignee_id)

    total = db.scalar(select(func.count(Task.id)).where(*filters)) or 0

    sort_columns = {
        "created_at": Task.created_at,
        "updated_at": Task.updated_at,
        "due_date": Task.due_date,
        "title": Task.title,
        "priority": Task.priority,
        "status": Task.status,
    }
    column = sort_columns.get(sort_by, Task.created_at)
    ordering = column.desc() if order == "desc" else column.asc()

    stmt = (
        select(Task)
        .options(joinedload(Task.assignee), joinedload(Task.creator))
        .where(*filters)
        .order_by(ordering, Task.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(db.scalars(stmt).unique().all())
    return items, int(total)


def create(db: Session, task: Task) -> Task:
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def save(db: Session, task: Task) -> Task:
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def delete(db: Session, task: Task) -> None:
    db.delete(task)
    db.commit()


def stats_for_projects(db: Session, project_ids: list[int], user_id: int) -> dict:
    if not project_ids:
        return {
            "total_tasks": 0,
            "completed_tasks": 0,
            "in_progress_tasks": 0,
            "todo_tasks": 0,
            "overdue_tasks": 0,
            "assigned_to_me": 0,
        }

    now = datetime.now(timezone.utc)
    stmt = select(
        func.count(Task.id),
        func.coalesce(
            func.sum(case((Task.status == TaskStatus.completed, 1), else_=0)), 0
        ),
        func.coalesce(
            func.sum(case((Task.status == TaskStatus.in_progress, 1), else_=0)), 0
        ),
        func.coalesce(func.sum(case((Task.status == TaskStatus.todo, 1), else_=0)), 0),
        func.coalesce(
            func.sum(
                case(
                    (
                        (Task.status != TaskStatus.completed)
                        & Task.due_date.is_not(None)
                        & (Task.due_date < now),
                        1,
                    ),
                    else_=0,
                )
            ),
            0,
        ),
    ).where(Task.project_id.in_(project_ids))

    total, completed, in_progress, todo, overdue = db.execute(stmt).one()

    assigned = (
        db.scalar(
            select(func.count(Task.id)).where(
                Task.project_id.in_(project_ids),
                Task.assignee_id == user_id,
                Task.status != TaskStatus.completed,
            )
        )
        or 0
    )

    return {
        "total_tasks": int(total or 0),
        "completed_tasks": int(completed or 0),
        "in_progress_tasks": int(in_progress or 0),
        "todo_tasks": int(todo or 0),
        "overdue_tasks": int(overdue or 0),
        "assigned_to_me": int(assigned),
    }


def recent_for_projects(
    db: Session, project_ids: list[int], limit: int = 5
) -> list[Task]:
    if not project_ids:
        return []
    stmt = (
        select(Task)
        .options(joinedload(Task.assignee), joinedload(Task.creator))
        .where(Task.project_id.in_(project_ids))
        .order_by(Task.updated_at.desc(), Task.id.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).unique().all())
