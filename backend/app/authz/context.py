from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.repositories import projects as project_repo


@dataclass(frozen=True)
class ProjectAccess:
    """Facts about a user's relationship to a project."""

    project: Project
    is_owner: bool
    is_member: bool


@dataclass(frozen=True)
class TaskAccess:
    """Facts about a user's relationship to a task and its project."""

    task: Task
    project: Project
    is_project_owner: bool
    is_project_member: bool
    is_creator: bool
    is_assignee: bool


def build_project_access(db: Session, user: User, project: Project) -> ProjectAccess:
    is_owner = project.owner_id == user.id
    is_member = (
        is_owner or project_repo.get_membership(db, project.id, user.id) is not None
    )
    return ProjectAccess(project=project, is_owner=is_owner, is_member=is_member)


def build_task_access(db: Session, user: User, task: Task) -> TaskAccess:
    project = task.project or project_repo.get(db, task.project_id)
    if project is None:  # pragma: no cover - defensive: the FK guarantees a project
        raise ValueError(f"Task {task.id} has no project")

    is_project_owner = project.owner_id == user.id
    is_project_member = (
        is_project_owner
        or project_repo.get_membership(db, project.id, user.id) is not None
    )
    return TaskAccess(
        task=task,
        project=project,
        is_project_owner=is_project_owner,
        is_project_member=is_project_member,
        is_creator=task.created_by == user.id,
        is_assignee=task.assignee_id == user.id,
    )
