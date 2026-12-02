from types import SimpleNamespace

from app.authz.actions import Action
from app.authz.context import ProjectAccess, TaskAccess
from app.authz.policies import POLICIES
from app.authz.engine import authorize
from app.core.exceptions import ForbiddenError
from app.models.task import TaskStatus
from app.models.user import User

import pytest


def project_access(is_owner=False, is_member=True):
    return ProjectAccess(
        project=SimpleNamespace(id=1, owner_id=1), is_owner=is_owner, is_member=is_member
    )


def task_access(status=TaskStatus.todo, owner=False, creator=False, assignee=False):
    task = SimpleNamespace(
        id=1,
        project_id=1,
        status=status,
        title="Task",
        description=None,
        priority="medium",
        assignee_id=2 if assignee else None,
        due_date=None,
    )
    project = SimpleNamespace(id=1, owner_id=1)
    return TaskAccess(
        task=task,
        project=project,
        is_project_owner=owner,
        is_project_member=owner or creator or assignee,
        is_creator=creator,
        is_assignee=assignee,
    )


def test_project_policies():
    assert POLICIES[Action.project_view](project_access()).allowed
    assert not POLICIES[Action.project_view](project_access(is_member=False)).allowed
    assert POLICIES[Action.project_update](project_access(is_owner=True)).allowed
    assert not POLICIES[Action.project_update](project_access()).allowed
    assert POLICIES[Action.project_delete](project_access(is_owner=True)).allowed


def test_task_update_policy():
    assert POLICIES[Action.task_update](task_access(creator=True)).allowed
    assert POLICIES[Action.task_update](task_access(assignee=True)).allowed
    assert not POLICIES[Action.task_update](task_access()).allowed


def test_task_delete_policy():
    assert POLICIES[Action.task_delete](task_access(status=TaskStatus.todo, owner=True)).allowed
    assert not POLICIES[Action.task_delete](
        task_access(status=TaskStatus.in_progress, owner=True)
    ).allowed
    assert not POLICIES[Action.task_delete](task_access(status=TaskStatus.todo)).allowed


def test_completion_policy_requires_information():
    denied = POLICIES[Action.task_complete](task_access(assignee=True))
    assert not denied.allowed
    assert "description" in denied.reason
    assert "due date" in denied.reason


def test_authorize_raises_for_denied_action():
    user = User(id=1, username="u", email="u@example.com", hashed_password="x")
    with pytest.raises(ForbiddenError):
        authorize(user, Action.task_delete, task_access())
