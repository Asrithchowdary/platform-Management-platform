from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_project
from app.authz import Action
from app.authz.context import ProjectAccess
from app.database import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse
from app.schemas.project import (
    AddMemberRequest,
    ProjectCreate,
    ProjectDetail,
    ProjectListResponse,
    ProjectMemberListResponse,
    ProjectMemberOut,
    ProjectOut,
    ProjectUpdate,
)
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["Projects"])

AUTH_RESPONSES = {
    401: {"model": ErrorResponse},
    403: {"model": ErrorResponse},
    404: {"model": ErrorResponse},
}


@router.get(
    "",
    response_model=ProjectListResponse,
    summary="List projects the current user belongs to",
    responses=AUTH_RESPONSES,
)
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectListResponse:
    return ProjectListResponse(
        items=project_service.list_projects_for_user(db, current_user)
    )


@router.post(
    "",
    response_model=ProjectDetail,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
    responses=AUTH_RESPONSES,
)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectDetail:
    return project_service.create_project(db, current_user, payload)


@router.get(
    "/{project_id}",
    response_model=ProjectDetail,
    summary="Get a project by id",
    responses=AUTH_RESPONSES,
)
def get_project(
    access: ProjectAccess = Depends(require_project(Action.project_view)),
    db: Session = Depends(get_db),
) -> ProjectDetail:
    return project_service.get_project_detail(db, access.project)


@router.patch(
    "/{project_id}",
    response_model=ProjectOut,
    summary="Update a project (owner only)",
    responses=AUTH_RESPONSES,
)
def update_project(
    payload: ProjectUpdate,
    access: ProjectAccess = Depends(require_project(Action.project_update)),
    db: Session = Depends(get_db),
) -> ProjectOut:
    return project_service.update_project(db, access.project, payload)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project (owner only)",
    responses=AUTH_RESPONSES,
)
def delete_project(
    access: ProjectAccess = Depends(require_project(Action.project_delete)),
    db: Session = Depends(get_db),
) -> None:
    project_service.delete_project(db, access.project)


@router.get(
    "/{project_id}/members",
    response_model=ProjectMemberListResponse,
    summary="List project members",
    responses=AUTH_RESPONSES,
)
def list_members(
    access: ProjectAccess = Depends(require_project(Action.project_view)),
    db: Session = Depends(get_db),
) -> ProjectMemberListResponse:
    return ProjectMemberListResponse(
        items=project_service.list_members(db, access.project)
    )


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberOut,
    status_code=status.HTTP_201_CREATED,
    summary="Add a member to a project by email (owner only)",
    responses=AUTH_RESPONSES,
)
def add_member(
    payload: AddMemberRequest,
    access: ProjectAccess = Depends(require_project(Action.project_member_add)),
    db: Session = Depends(get_db),
) -> ProjectMemberOut:
    return project_service.add_member(db, access.project, payload.email)


@router.delete(
    "/{project_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a member from a project (owner only)",
    responses=AUTH_RESPONSES,
)
def remove_member(
    user_id: int,
    access: ProjectAccess = Depends(require_project(Action.project_member_remove)),
    db: Session = Depends(get_db),
) -> None:
    project_service.remove_member(db, access.project, user_id)
