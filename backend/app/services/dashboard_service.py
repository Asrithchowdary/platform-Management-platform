from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories import projects as project_repo
from app.repositories import tasks as task_repo
from app.schemas.dashboard import DashboardStats
from app.schemas.task import TaskOut


def get_dashboard_stats(db: Session, user: User) -> DashboardStats:
    projects = project_repo.list_for_user(db, user.id)
    project_ids = [project.id for project in projects]

    task_counts = project_repo.task_counts(db, project_ids)
    # "Active" = the project still has at least one task that is not completed.
    active_projects = sum(
        1 for total, completed in task_counts.values() if total > completed
    )

    stats = task_repo.stats_for_projects(db, project_ids, user.id)
    recent_tasks = task_repo.recent_for_projects(db, project_ids, limit=5)

    return DashboardStats(
        total_projects=len(projects),
        active_projects=active_projects,
        total_tasks=stats["total_tasks"],
        completed_tasks=stats["completed_tasks"],
        pending_tasks=stats["total_tasks"] - stats["completed_tasks"],
        in_progress_tasks=stats["in_progress_tasks"],
        todo_tasks=stats["todo_tasks"],
        overdue_tasks=stats["overdue_tasks"],
        assigned_to_me=stats["assigned_to_me"],
        recent_tasks=[TaskOut.model_validate(task) for task in recent_tasks],
    )
