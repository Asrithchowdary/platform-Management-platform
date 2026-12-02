from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_user,
    require_project,
    require_task,
    require_task_update,
)
from app.authz import Action
from app.authz.context import ProjectAccess, TaskAccess
from app.database import get_db
from app.models.task import TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.common import ErrorResponse
from app.schemas.task import (
    TaskCreate,
    TaskListResponse,
    TaskOut,
    TaskSortBy,
    TaskSortOrder,
    TaskUpdate,
)
from app.services import task_service

router = APIRouter(tags=["Tasks"])

AUTH_RESPONSES = {
    401: {"model": ErrorResponse},
    403: {"model": ErrorResponse},
    404: {"model": ErrorResponse},
}


@router.post(
    "/projects/{project_id}/tasks",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task in a project",
    responses=AUTH_RESPONSES,
)
def create_task(
    payload: TaskCreate,
    access: ProjectAccess = Depends(require_project(Action.task_create)),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    return task_service.create_task(db, access.project.id, current_user, payload)


@router.get(
    "/projects/{project_id}/tasks",
    response_model=TaskListResponse,
    summary="List, search, filter and paginate project tasks",
    responses=AUTH_RESPONSES,
)
def list_tasks(
    project_id: int,
    access: ProjectAccess = Depends(require_project(Action.project_view)),
    db: Session = Depends(get_db),
    page: int = Query(default=1, ge=1, description="Page number, starting at 1"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: str | None = Query(
        default=None, max_length=200, description="Title/description search"
    ),
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = Query(default=None),
    assignee_id: int | None = Query(default=None, ge=1),
    sort_by: TaskSortBy = Query(default="created_at"),
    order: TaskSortOrder = Query(default="desc"),
) -> TaskListResponse:
    return task_service.list_tasks(
        db,
        access.project.id,
        search=search,
        status=status_filter,
        priority=priority,
        assignee_id=assignee_id,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order,
    )


@router.get(
    "/tasks/{task_id}",
    response_model=TaskOut,
    summary="Get a task by id",
    responses=AUTH_RESPONSES,
)
def get_task(
    access: TaskAccess = Depends(require_task(Action.task_view)),
) -> TaskOut:
    return TaskOut.model_validate(access.task)


@router.patch(
    "/tasks/{task_id}",
    response_model=TaskOut,
    summary="Update a task (creator or assignee)",
    responses=AUTH_RESPONSES,
)
def update_task(
    payload: TaskUpdate,
    access: TaskAccess = Depends(require_task_update),
    db: Session = Depends(get_db),
) -> TaskOut:
    return task_service.update_task(db, access.task, payload)


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a todo task (project owner only)",
    responses=AUTH_RESPONSES,
)
def delete_task(
    access: TaskAccess = Depends(require_task(Action.task_delete)),
    db: Session = Depends(get_db),
) -> None:
    task_service.delete_task(db, access.task)
