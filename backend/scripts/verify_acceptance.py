"""End-to-end acceptance checks against a running backend.

Usage (backend running on port 8000, demo data seeded):
    python -m scripts.verify_acceptance

Creates a temporary project, exercises every policy rule, prints a PASS/FAIL
table, then deletes the project.
"""

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api/v1"
DEMO_PASSWORD = "Password123!"


def call(method, path, token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method)
    if data:
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(request) as response:
            raw = response.read().decode()
            return response.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = None
        return exc.code, parsed


def login(email, password):
    status, body = call("POST", "/auth/login", body={"email": email, "password": password})
    if status != 200:
        raise SystemExit(f"Cannot log in as {email}: HTTP {status} {body}")
    return body["access_token"], body["user"]


results = []


def check(name, condition, detail=""):
    results.append((name, bool(condition), detail))


def main():
    admin_token, admin = login("asrith@gmail.com", "asrith@11")
    bob_token, bob = login("bob@example.com", DEMO_PASSWORD)
    alice_token, _ = login("alice@example.com", DEMO_PASSWORD)
    carol_token, _ = login("carol@example.com", DEMO_PASSWORD)

    status, project = call(
        "POST",
        "/projects",
        admin_token,
        {"name": "Acceptance Run", "description": "Temporary automated checks"},
    )
    check("1. Dashboard/API reachable and project created", status == 201, f"HTTP {status}")
    project_id = project["id"]
    check(
        "2. Create project makes creator the owner",
        project["owner"]["id"] == admin["id"] and project["member_count"] == 1,
        f"members={project['member_count']}",
    )

    status, _ = call("POST", f"/projects/{project_id}/members", admin_token, {"email": "bob@example.com"})
    check("3a. Owner adds bob", status == 201, f"HTTP {status}")
    status, _ = call("POST", f"/projects/{project_id}/members", admin_token, {"email": "alice@example.com"})
    check("3b. Owner adds alice", status == 201, f"HTTP {status}")
    status, _ = call("POST", f"/projects/{project_id}/members", bob_token, {"email": "carol@example.com"})
    check("3c. Non-owner cannot add members", status == 403, f"HTTP {status}")
    status, _ = call("GET", f"/projects/{project_id}", carol_token)
    check("3d. Outsider cannot view the project", status == 403, f"HTTP {status}")
    status, _ = call("GET", f"/projects/{project_id}", bob_token)
    check("3e. Member can view the project", status == 200, f"HTTP {status}")

    status, task = call(
        "POST",
        f"/projects/{project_id}/tasks",
        bob_token,
        {"title": "Incomplete task", "priority": "high"},
    )
    check("4a. Member creates a task in todo", status == 201 and task["status"] == "todo", f"HTTP {status}")
    task_id = task["id"]
    status, _ = call("POST", f"/projects/{project_id}/tasks", carol_token, {"title": "Nope", "priority": "low"})
    check("4b. Outsider cannot create tasks", status == 403, f"HTTP {status}")
    status, _ = call("PATCH", f"/tasks/{task_id}", alice_token, {"title": "hijack"})
    check("4c. Member who is not creator/assignee cannot edit", status == 403, f"HTTP {status}")
    status, _ = call("PATCH", f"/tasks/{task_id}", bob_token, {"title": "Renamed by creator"})
    check("4d. Creator can edit the task", status == 200, f"HTTP {status}")

    status, body = call("PATCH", f"/tasks/{task_id}", bob_token, {"status": "completed"})
    message = ((body or {}).get("error") or {}).get("message", "").lower()
    check("6. Completing without required fields is denied", status == 403 and "description" in message, f"HTTP {status}")

    status, _ = call(
        "PATCH",
        f"/tasks/{task_id}",
        bob_token,
        {"description": "All details", "assignee_id": bob["id"], "due_date": "2030-01-01T00:00:00Z"},
    )
    check("6b. Required fields can be filled in", status == 200, f"HTTP {status}")
    status, completed = call("PATCH", f"/tasks/{task_id}", bob_token, {"status": "completed"})
    check(
        "7. Valid task completes and gets a timestamp",
        status == 200 and completed["status"] == "completed" and completed["completed_at"] is not None,
        f"HTTP {status}",
    )
    status, _ = call("DELETE", f"/tasks/{task_id}", admin_token)
    check("8b. Owner cannot delete a completed task", status == 403, f"HTTP {status}")

    status, deletable = call("POST", f"/projects/{project_id}/tasks", admin_token, {"title": "Todo to delete", "priority": "low"})
    check("8c. Owner creates a todo task", status == 201, f"HTTP {status}")
    status, _ = call("DELETE", f"/tasks/{deletable['id']}", bob_token)
    check("8d. Non-owner cannot delete a task", status == 403, f"HTTP {status}")
    status, _ = call("DELETE", f"/tasks/{deletable['id']}", admin_token)
    check("8. Owner deletes a todo task", status == 204, f"HTTP {status}")

    status, active = call("POST", f"/projects/{project_id}/tasks", admin_token, {"title": "In progress", "priority": "medium"})
    status, _ = call("PATCH", f"/tasks/{active['id']}", admin_token, {"status": "in_progress"})
    check("9a. Task moved to in progress", status == 200, f"HTTP {status}")
    status, _ = call("DELETE", f"/tasks/{active['id']}", admin_token)
    check("9. Owner cannot delete an in-progress task", status == 403, f"HTTP {status}")

    for index in range(9):
        call("POST", f"/projects/{project_id}/tasks", admin_token, {"title": f"Pagination {index}", "priority": "low"})
    status, listing = call("GET", f"/projects/{project_id}/tasks?page=1&page_size=4", admin_token)
    check(
        "5a. Pagination metadata is correct",
        status == 200 and listing["meta"]["total"] >= 9 and listing["meta"]["total_pages"] >= 2,
        f"total={listing['meta']['total']} pages={listing['meta']['total_pages']}",
    )
    status, listing = call("GET", f"/projects/{project_id}/tasks?search=Pagination&status=todo&priority=low", admin_token)
    check("5b. Search and filters work", status == 200 and listing["meta"]["total"] == 9, f"total={listing['meta']['total']}")

    status, stats = call("GET", "/dashboard/stats", admin_token)
    check("1b. Dashboard statistics load", status == 200 and "total_projects" in stats, f"HTTP {status}")

    status, _ = call("DELETE", f"/projects/{project_id}", admin_token)
    check("Cleanup: owner deletes the project", status == 204, f"HTTP {status}")

    status, _ = call("POST", "/auth/logout", admin_token)
    check("10a. Logout succeeds", status == 204, f"HTTP {status}")
    status, _ = call("GET", "/auth/me", admin_token)
    check("10b. Revoked token is rejected", status == 401, f"HTTP {status}")

    failures = 0
    print("\n" + "=" * 74)
    print(f"{'RESULT':8} CHECK")
    print("=" * 74)
    for name, passed, detail in results:
        if not passed:
            failures += 1
        print(f"{'PASS' if passed else 'FAIL':8} {name}" + (f"  ({detail})" if detail and not passed else ""))
    print("=" * 74)
    print(f"{len(results) - failures}/{len(results)} checks passed")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
