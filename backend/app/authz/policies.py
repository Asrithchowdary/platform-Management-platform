"""Central policy definitions.

Every rule receives the facts about the requesting user's relationship to the
resource, plus the optional incoming payload. Rules are pure functions and never
touch the database, which makes them trivial to unit test.
"""

from dataclasses import dataclass

from app.authz.actions import Action
from app.authz.context import ProjectAccess, TaskAccess
from app.models.task import TaskStatus


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str | None = None


ALLOW = Decision(allowed=True)


def deny(reason: str) -> Decision:
    return Decision(allowed=False, reason=reason)


# Fields that must be present before a task can be marked as completed.
REQUIRED_FOR_COMPLETION = (
    "title",
    "description",
    "priority",
    "assignee_id",
    "due_date",
)

FIELD_LABELS = {
    "title": "title",
    "description": "description",
    "priority": "priority",
    "assignee_id": "assignee",
    "due_date": "due date",
}


def _effective(task, payload: dict | None, field: str):
    if payload and field in payload:
        return payload[field]
    return getattr(task, field, None)


# ---------------------------------------------------------------------------
# Project policies
# ---------------------------------------------------------------------------


def can_view_project(access: ProjectAccess, payload: dict | None = None) -> Decision:
    if access.is_member:
        return ALLOW
    return deny("You must be a member of this project to view it")


def can_update_project(access: ProjectAccess, payload: dict | None = None) -> Decision:
    if access.is_owner:
        return ALLOW
    return deny("Only the project owner can update this project")


def can_delete_project(access: ProjectAccess, payload: dict | None = None) -> Decision:
    if access.is_owner:
        return ALLOW
    return deny("Only the project owner can delete this project")


def can_add_project_member(
    access: ProjectAccess, payload: dict | None = None
) -> Decision:
    if access.is_owner:
        return ALLOW
    return deny("Only the project owner can add members")


def can_remove_project_member(
    access: ProjectAccess, payload: dict | None = None
) -> Decision:
    if access.is_owner:
        return ALLOW
    return deny("Only the project owner can remove members")


# ---------------------------------------------------------------------------
# Task policies
# ---------------------------------------------------------------------------


def can_create_task(access: ProjectAccess, payload: dict | None = None) -> Decision:
    if access.is_member:
        return ALLOW
    return deny("Only project members can create tasks")


def can_view_task(access: TaskAccess, payload: dict | None = None) -> Decision:
    if access.is_project_member:
        return ALLOW
    return deny("You must be a member of this project to view its tasks")


def can_update_task(access: TaskAccess, payload: dict | None = None) -> Decision:
    if access.is_creator or access.is_assignee:
        return ALLOW
    return deny("Only the task creator or the assignee can update this task")


def can_delete_task(access: TaskAccess, payload: dict | None = None) -> Decision:
    if not access.is_project_owner:
        return deny("Only the project owner can delete tasks")
    if access.task.status != TaskStatus.todo:
        return deny("Only tasks with status 'todo' can be deleted")
    return ALLOW


def can_complete_task(access: TaskAccess, payload: dict | None = None) -> Decision:
    task = access.task
    missing = [
        FIELD_LABELS[field]
        for field in REQUIRED_FOR_COMPLETION
        if _effective(task, payload, field) in (None, "")
    ]
    if missing:
        return deny(
            "The task cannot be completed until the following information is "
            f"provided: {', '.join(missing)}"
        )
    return ALLOW


POLICIES = {
    Action.project_view: can_view_project,
    Action.project_update: can_update_project,
    Action.project_delete: can_delete_project,
    Action.project_member_add: can_add_project_member,
    Action.project_member_remove: can_remove_project_member,
    Action.task_view: can_view_task,
    Action.task_create: can_create_task,
    Action.task_update: can_update_task,
    Action.task_delete: can_delete_task,
    Action.task_complete: can_complete_task,
}
