from enum import Enum


class Action(str, Enum):
    """Actions that can be authorized by the policy engine."""

    project_view = "project:view"
    project_update = "project:update"
    project_delete = "project:delete"
    project_member_add = "project:member:add"
    project_member_remove = "project:member:remove"

    task_view = "task:view"
    task_create = "task:create"
    task_update = "task:update"
    task_delete = "task:delete"
    task_complete = "task:complete"
