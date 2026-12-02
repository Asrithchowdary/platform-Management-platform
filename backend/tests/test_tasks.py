from types import SimpleNamespace

import pytest


@pytest.fixture
def workspace(client, register, auth_header, create_project, add_member):
    owner = register("owner")
    member = register("member")
    other_member = register("other")
    outsider = register("outsider")
    project = create_project(owner, "Alpha")
    add_member(project["id"], owner, member["user"]["email"])
    add_member(project["id"], owner, other_member["user"]["email"])
    return SimpleNamespace(
        owner=owner,
        member=member,
        other_member=other_member,
        outsider=outsider,
        project=project,
        client=client,
        auth_header=auth_header,
    )


def make_task(ws, token, **overrides):
    payload = {"title": "A task", "priority": "medium"}
    payload.update(overrides)
    return ws.client.post(
        f"/api/v1/projects/{ws.project['id']}/tasks",
        json=payload,
        headers=ws.auth_header(token),
    )


def test_member_can_create_task(ws):
    response = make_task(ws, ws.member, description="Do the thing")
    assert response.status_code == 201
    task = response.json()
    assert task["status"] == "todo"
    assert task["creator"]["username"] == "member"
    assert task["project_id"] == ws.project["id"]


def test_non_member_cannot_create_task(ws):
    response = make_task(ws, ws.outsider)
    assert response.status_code == 403


def test_assignee_must_be_project_member(ws):
    response = make_task(ws, ws.owner, assignee_id=ws.outsider["user"]["id"])
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_search_filter_and_pagination(ws):
    assert make_task(ws, ws.owner, title="Fix login bug", priority="high").status_code == 201
    assert make_task(ws, ws.owner, title="Write docs", priority="low").status_code == 201
    in_progress = make_task(ws, ws.owner, title="Deploy release", priority="high").json()
    ws.client.patch(
        f"/api/v1/tasks/{in_progress['id']}",
        json={"status": "in_progress"},
        headers=ws.auth_header(ws.owner),
    )

    base = f"/api/v1/projects/{ws.project['id']}/tasks"
    headers = ws.auth_header(ws.member)

    searched = ws.client.get(base, params={"search": "login"}, headers=headers).json()
    assert searched["meta"]["total"] == 1
    assert searched["items"][0]["title"] == "Fix login bug"

    todo = ws.client.get(base, params={"status": "todo"}, headers=headers).json()
    assert todo["meta"]["total"] == 2

    high = ws.client.get(base, params={"priority": "high"}, headers=headers).json()
    assert high["meta"]["total"] == 2

    page = ws.client.get(
        base, params={"page": 2, "page_size": 2}, headers=headers
    ).json()
    assert page["meta"]["total"] == 3
    assert page["meta"]["total_pages"] == 2
    assert len(page["items"]) == 1


def test_task_visibility_requires_membership(ws):
    task = make_task(ws, ws.owner).json()
    response = ws.client.get(
        f"/api/v1/tasks/{task['id']}", headers=ws.auth_header(ws.outsider)
    )
    assert response.status_code == 403


def test_update_allowed_for_creator_or_assignee_only(ws):
    task = make_task(ws, ws.owner, assignee_id=ws.member["user"]["id"]).json()

    # The assignee can update.
    response = ws.client.patch(
        f"/api/v1/tasks/{task['id']}",
        json={"title": "Updated by assignee"},
        headers=ws.auth_header(ws.member),
    )
    assert response.status_code == 200

    # Another member who is neither creator nor assignee cannot.
    response = ws.client.patch(
        f"/api/v1/tasks/{task['id']}",
        json={"title": "Nope"},
        headers=ws.auth_header(ws.other_member),
    )
    assert response.status_code == 403


def test_completion_requires_assignee_and_required_fields(ws):
    task = make_task(ws, ws.member, title="Incomplete").json()

    response = ws.client.patch(
        f"/api/v1/tasks/{task['id']}",
        json={"status": "completed"},
        headers=ws.auth_header(ws.member),
    )
    assert response.status_code == 403
    message = response.json()["error"]["message"]
    assert "assignee" in message
    assert "due date" in message


def test_completion_succeeds_and_sets_timestamp(ws):
    task = make_task(
        ws,
        ws.member,
        title="Ready",
        description="Everything is here",
        due_date="2030-01-01T00:00:00Z",
        assignee_id=ws.member["user"]["id"],
    ).json()

    response = ws.client.patch(
        f"/api/v1/tasks/{task['id']}",
        json={"status": "completed"},
        headers=ws.auth_header(ws.member),
    )
    assert response.status_code == 200
    completed = response.json()
    assert completed["status"] == "completed"
    assert completed["completed_at"] is not None

    reopened = ws.client.patch(
        f"/api/v1/tasks/{task['id']}",
        json={"status": "in_progress"},
        headers=ws.auth_header(ws.member),
    )
    assert reopened.status_code == 200
    assert reopened.json()["completed_at"] is None


def test_delete_requires_todo_status_and_project_owner(ws):
    todo_task = make_task(ws, ws.member, title="Todo task").json()

    # The creator cannot delete it; only the project owner can.
    forbidden = ws.client.delete(
        f"/api/v1/tasks/{todo_task['id']}", headers=ws.auth_header(ws.member)
    )
    assert forbidden.status_code == 403

    deleted = ws.client.delete(
        f"/api/v1/tasks/{todo_task['id']}", headers=ws.auth_header(ws.owner)
    )
    assert deleted.status_code == 204

    in_progress = make_task(ws, ws.owner, title="Active task").json()
    ws.client.patch(
        f"/api/v1/tasks/{in_progress['id']}",
        json={"status": "in_progress"},
        headers=ws.auth_header(ws.owner),
    )
    cannot_delete = ws.client.delete(
        f"/api/v1/tasks/{in_progress['id']}", headers=ws.auth_header(ws.owner)
    )
    assert cannot_delete.status_code == 403


def test_page_size_is_bounded(ws):
    response = ws.client.get(
        f"/api/v1/projects/{ws.project['id']}/tasks",
        params={"page_size": 500},
        headers=ws.auth_header(ws.owner),
    )
    assert response.status_code == 422
