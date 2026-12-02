import logging
from typing import Any

from app.authz.actions import Action
from app.authz.context import ProjectAccess, TaskAccess
from app.authz.policies import POLICIES
from app.core.exceptions import ForbiddenError
from app.models.user import User

logger = logging.getLogger(__name__)


def authorize(
    user: User,
    action: Action,
    resource: ProjectAccess | TaskAccess,
    payload: dict[str, Any] | None = None,
) -> None:
    """Evaluate a policy for (user, action, resource).

    This is the single entry point for authorization decisions. Controllers and
    services never implement authorization rules themselves.

    Raises:
        ForbiddenError: when the policy denies the action.
    """
    policy = POLICIES.get(action)
    if policy is None:  # pragma: no cover - programming error
        raise ForbiddenError("No policy is defined for this action")

    decision = policy(resource, payload)
    if not decision.allowed:
        logger.info(
            "Authorization denied: user=%s action=%s reason=%s",
            user.id,
            action.value,
            decision.reason,
        )
        raise ForbiddenError(
            decision.reason or "You are not allowed to perform this action"
        )
