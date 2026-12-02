from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationFailedError
from app.models.project import Project
from app.models.user import User
from app.repositories import projects as project_repo
from app.schemas.project import (
    ProjectCreate,
    ProjectDetail,
    ProjectMemberOut,
    ProjectOut,
    ProjectUpdate,
)
from app.schemas.user import UserOut


def _to_out(
    project: Project, member_count: int, counts: tuple[int, int]
) -> ProjectOut:
    total_tasks, completed_tasks = counts
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description,
        owner=UserOut.model_validate(project.owner),
        member_count=member_count,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def list_projects_for_user(db: Session, user: User) -> list[ProjectOut]:
    projects = project_repo.list_for_user(db, user.id)
    project_ids = [project.id for project in projects]
    task_counts = project_repo.task_counts(db, project_ids)
    member_counts = project_repo.member_counts(db, project_ids)
    return [
        _to_out(
            project,
            member_counts.get(project.id, 0),
            task_counts.get(project.id, (0, 0)),
        )
        for project in projects
    ]


def get_project_detail(db: Session, project: Project) -> ProjectDetail:
    counts = project_repo.task_counts(db, [project.id]).get(project.id, (0, 0))
    members = project_repo.list_members(db, project.id)
    base = _to_out(project, len(members), counts)
    return ProjectDetail(
        **base.model_dump(),
        members=[
            ProjectMemberOut(
                user=UserOut.model_validate(member.user),
                joined_at=member.joined_at,
            )
            for member in members
        ],
    )


def create_project(db: Session, user: User, payload: ProjectCreate) -> ProjectDetail:
    project = Project(
        name=payload.name,
        description=payload.description,
        owner_id=user.id,
    )
    project_repo.create(db, project)
    # The owner is also a member so membership-based queries stay simple.
    project_repo.add_member(db, project.id, user.id)
    db.commit()
    db.refresh(project)
    project = project_repo.get(db, project.id)
    return get_project_detail(db, project)


def update_project(
    db: Session, project: Project, payload: ProjectUpdate
) -> ProjectOut:
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    counts = project_repo.task_counts(db, [project.id]).get(project.id, (0, 0))
    member_count = project_repo.member_counts(db, [project.id]).get(project.id, 0)
    return _to_out(project, member_count, counts)


def delete_project(db: Session, project: Project) -> None:
    project_repo.delete(db, project)


def add_member(db: Session, project: Project, email: str) -> ProjectMemberOut:
    user = project_repo.find_user_by_email(db, email)
    if user is None:
        raise NotFoundError("No user was found with that email address")
    if project_repo.get_membership(db, project.id, user.id):
        raise ConflictError("This user is already a member of the project")
    membership = project_repo.add_member(db, project.id, user.id)
    return ProjectMemberOut(
        user=UserOut.model_validate(user),
        joined_at=membership.joined_at,
    )


def remove_member(db: Session, project: Project, user_id: int) -> None:
    if project.owner_id == user_id:
        raise ValidationFailedError(
            "The project owner cannot be removed from the project"
        )
    membership = project_repo.get_membership(db, project.id, user_id)
    if membership is None:
        raise NotFoundError("This user is not a member of the project")
    project_repo.remove_member(db, membership)


def list_members(db: Session, project: Project) -> list[ProjectMemberOut]:
    return [
        ProjectMemberOut(
            user=UserOut.model_validate(member.user),
            joined_at=member.joined_at,
        )
        for member in project_repo.list_members(db, project.id)
    ]
