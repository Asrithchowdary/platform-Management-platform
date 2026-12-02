from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.authz import Action, authorize, build_project_access, build_task_access
from app.authz.context import ProjectAccess, TaskAccess
from app.core.exceptions import NotFoundError, UnauthorizedError
from app.core.security import decode_token
from app.database import get_db
from app.models.task import TaskStatus
from app.models.user import User
from app.repositories import projects as project_repo
from app.repositories import tasks as task_repo
from app.repositories import tokens as token_repo
from app.repositories import users as user_repo
from app.schemas.task import TaskUpdate

bearer_scheme = HTTPBearer(auto_error=False)


def get_token_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    if credentials is None:
        raise UnauthorizedError("Authentication credentials were not provided")
    try:
        claims = decode_token(credentials.credentials)
    except JWTError:
        raise UnauthorizedError("Invalid or expired token")

    if claims.get("type") != "access":
        raise UnauthorizedError("Invalid token type")
    if token_repo.is_revoked(db, claims.get("jti", "")):
        raise UnauthorizedError("Token has been revoked")
    return claims


def get_current_user(
    claims: dict = Depends(get_token_claims),
    db: Session = Depends(get_db),
) -> User:
    subject = claims.get("sub")
    try:
        user_id = int(subject)
    except (TypeError, ValueError):
        raise UnauthorizedError("Invalid token subject")

    user = user_repo.get_by_id(db, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User not found or inactive")
    return user


def require_project(action: Action):
    """Build a dependency that loads a project and authorizes an action."""

    def dependency(
        project_id: int,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user),
    ) -> ProjectAccess:
        project = project_repo.get(db, project_id)
        if project is None:
            raise NotFoundError("Project not found")
        access = build_project_access(db, user, project)
        authorize(user, action, access)
        return access

    return dependency


def require_task(action: Action):
    """Build a dependency that loads a task and authorizes an action."""

    def dependency(
        task_id: int,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user),
    ) -> TaskAccess:
        task = task_repo.get(db, task_id)
        if task is None:
            raise NotFoundError("Task not found")
        access = build_task_access(db, user, task)
        authorize(user, action, access)
        return access

    return dependency


def require_task_update(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> TaskAccess:
    """Authorize task updates, including the transition to Completed."""
    task = task_repo.get(db, task_id)
    if task is None:
        raise NotFoundError("Task not found")

    access = build_task_access(db, user, task)
    authorize(user, Action.task_update, access)

    if payload.status == TaskStatus.completed and task.status != TaskStatus.completed:
        authorize(
            user,
            Action.task_complete,
            access,
            payload.model_dump(exclude_unset=True),
        )
    return access
