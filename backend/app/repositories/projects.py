from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.project import Project, ProjectMember
from app.models.task import Task, TaskStatus
from app.models.user import User


def get(db: Session, project_id: int) -> Project | None:
    return db.scalar(
        select(Project)
        .options(joinedload(Project.owner))
        .where(Project.id == project_id)
    )


def list_for_user(db: Session, user_id: int) -> list[Project]:
    stmt = (
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .options(joinedload(Project.owner))
        .where(ProjectMember.user_id == user_id)
        .order_by(Project.updated_at.desc(), Project.id.desc())
    )
    return list(db.scalars(stmt).unique().all())


def task_counts(db: Session, project_ids: list[int]) -> dict[int, tuple[int, int]]:
    """Return {project_id: (total_tasks, completed_tasks)} for the given projects."""
    if not project_ids:
        return {}
    stmt = (
        select(
            Task.project_id,
            func.count(Task.id),
            func.coalesce(
                func.sum(case((Task.status == TaskStatus.completed, 1), else_=0)), 0
            ),
        )
        .where(Task.project_id.in_(project_ids))
        .group_by(Task.project_id)
    )
    return {
        project_id: (int(total or 0), int(completed or 0))
        for project_id, total, completed in db.execute(stmt).all()
    }


def member_counts(db: Session, project_ids: list[int]) -> dict[int, int]:
    if not project_ids:
        return {}
    stmt = (
        select(ProjectMember.project_id, func.count(ProjectMember.id))
        .where(ProjectMember.project_id.in_(project_ids))
        .group_by(ProjectMember.project_id)
    )
    return {project_id: int(count) for project_id, count in db.execute(stmt).all()}


def create(db: Session, project: Project) -> Project:
    db.add(project)
    db.flush()
    return project


def delete(db: Session, project: Project) -> None:
    db.delete(project)
    db.commit()


def get_membership(db: Session, project_id: int, user_id: int) -> ProjectMember | None:
    return db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )


def add_member(db: Session, project_id: int, user_id: int) -> ProjectMember:
    membership = ProjectMember(project_id=project_id, user_id=user_id)
    db.add(membership)
    db.commit()
    db.refresh(membership)
    return membership


def remove_member(db: Session, membership: ProjectMember) -> None:
    db.delete(membership)
    db.commit()


def list_members(db: Session, project_id: int) -> list[ProjectMember]:
    stmt = (
        select(ProjectMember)
        .options(joinedload(ProjectMember.user))
        .where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.joined_at.asc(), ProjectMember.id.asc())
    )
    return list(db.scalars(stmt).all())


def find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))
