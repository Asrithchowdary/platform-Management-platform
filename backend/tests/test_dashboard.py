def test_dashboard_stats(client, register, auth_header, create_project):
    owner = register("owner")
    project = create_project(owner, "Dashboard project")
    headers = auth_header(owner)

    def create(title, **extra):
        payload = {"title": title, "priority": "medium"}
        payload.update(extra)
        response = client.post(
            f"/api/v1/projects/{project['id']}/tasks", json=payload, headers=headers
        )
        assert response.status_code == 201, response.text
        return response.json()

    create("Todo task")
    create("Active task")
    completed = create(
        "Done task",
        description="Complete",
        due_date="2030-01-01T00:00:00Z",
        assignee_id=owner["user"]["id"],
    )
    client.patch(
        f"/api/v1/tasks/{completed['id']}",
        json={"status": "completed"},
        headers=headers,
    )

    stats = client.get("/api/v1/dashboard/stats", headers=headers).json()
    assert stats["total_projects"] == 1
    assert stats["active_projects"] == 1
    assert stats["total_tasks"] == 3
    assert stats["completed_tasks"] == 1
    assert stats["pending_tasks"] == 2
    assert stats["todo_tasks"] == 2
    assert len(stats["recent_tasks"]) == 3


def test_dashboard_requires_auth(client):
    assert client.get("/api/v1/dashboard/stats").status_code == 401
