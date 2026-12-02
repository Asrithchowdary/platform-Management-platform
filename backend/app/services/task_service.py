from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationFailedError
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.repositories import projects as project_repo
from app.repositories import tasks as task_repo
from app.repositories import users as user_repo
from app.schemas.common import PaginationMeta
from app.schemas.task import TaskCreate, TaskListResponse, TaskOut, TaskUpdate


def _validate_assignee(db: Session, project_id: int, assignee_id: int) -> None:
    user = user_repo.get_by_id(db, assignee_id)
    if user is None:
        raise NotFoundError("The selected assignee does not exist")
    if project_repo.get_membership(db, project_id, assignee_id) is None:
        raise ValidationFailedError("The assignee must be a member of the project")


def create_task(
    db: Session, project_id: int, creator: User, payload: TaskCreate
) -> TaskOut:
    if payload.assignee_id is not None:
        _validate_assignee(db, project_id, payload.assignee_id)

    task = Task(
        project_id=project_id,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        assignee_id=payload.assignee_id,
        due_date=payload.due_date,
        created_by=creator.id,
        status=TaskStatus.todo,
    )
    task = task_repo.create(db, task)
    return TaskOut.model_validate(task)


def update_task(db: Session, task: Task, payload: TaskUpdate) -> TaskOut:
    data = payload.model_dump(exclude_unset=True)

    if data.get("assignee_id") is not None:
        _validate_assignee(db, task.project_id, data["assignee_id"])

    previous_status = task.status
    for field, value in data.items():
        setattr(task, field, value)

    if task.status == TaskStatus.completed and previous_status != TaskStatus.completed:
        task.completed_at = datetime.now(timezone.utc)
    elif task.status != TaskStatus.completed:
        task.completed_at = None

    task = task_repo.save(db, task)
    return TaskOut.model_validate(task)


def delete_task(db: Session, task: Task) -> None:
    task_repo.delete(db, task)


def list_tasks(
    db: Session,
    project_id: int,
    *,
    search: str | None,
    status: TaskStatus | None,
    priority,
    assignee_id: int | None,
    page: int,
    page_size: int,
    sort_by: str,
    order: str,
) -> TaskListResponse:
    items, total = task_repo.list_for_project(
        db,
        project_id,
        search=search,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order,
    )
    total_pages = (total + page_size - 1) // page_size if total else 0
    return TaskListResponse(
        items=[TaskOut.model_validate(task) for task in items],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )
