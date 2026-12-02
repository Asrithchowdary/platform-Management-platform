from pydantic import BaseModel

from app.schemas.task import TaskOut


class DashboardStats(BaseModel):
    total_projects: int
    active_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    in_progress_tasks: int
    todo_tasks: int
    overdue_tasks: int
    assigned_to_me: int
    recent_tasks: list[TaskOut]
