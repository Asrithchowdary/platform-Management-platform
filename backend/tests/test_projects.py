def test_create_project_makes_owner_a_member(client, register, auth_header):
    owner = register("owner")
    response = client.post(
        "/api/v1/projects",
        json={"name": "Website", "description": "Redesign"},
        headers=auth_header(owner),
    )
    assert response.status_code == 201
    project = response.json()
    assert project["owner"]["username"] == "owner"
    assert project["member_count"] == 1
    assert project["members"][0]["user"]["username"] == "owner"


def test_project_visibility_is_members_only(
    client, register, auth_header, create_project, add_member
):
    owner = register("owner")
    member = register("member")
    outsider = register("outsider")
    project = create_project(owner, "Private")

    response = client.get(
        f"/api/v1/projects/{project['id']}", headers=auth_header(outsider)
    )
    assert response.status_code == 403

    add_member(project["id"], owner, member["user"]["email"])
    response = client.get(
        f"/api/v1/projects/{project['id']}", headers=auth_header(member)
    )
    assert response.status_code == 200

    listed = client.get("/api/v1/projects", headers=auth_header(member)).json()
    assert [item["id"] for item in listed["items"]] == [project["id"]]


def test_project_listing_excludes_non_member_projects(
    client, register, auth_header, create_project
):
    alice = register("alice")
    bob = register("bob")
    create_project(alice, "Alice project")
    create_project(bob, "Bob project")

    items = client.get("/api/v1/projects", headers=auth_header(alice)).json()["items"]
    assert len(items) == 1
    assert items[0]["name"] == "Alice project"


def test_only_owner_can_update_or_delete(
    client, register, auth_header, create_project, add_member
):
    owner = register("owner")
    member = register("member")
    project = create_project(owner)
    add_member(project["id"], owner, member["user"]["email"])

    forbidden = client.patch(
        f"/api/v1/projects/{project['id']}",
        json={"name": "Renamed"},
        headers=auth_header(member),
    )
    assert forbidden.status_code == 403

    updated = client.patch(
        f"/api/v1/projects/{project['id']}",
        json={"name": "Renamed"},
        headers=auth_header(owner),
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Renamed"

    forbidden_delete = client.delete(
        f"/api/v1/projects/{project['id']}", headers=auth_header(member)
    )
    assert forbidden_delete.status_code == 403

    deleted = client.delete(
        f"/api/v1/projects/{project['id']}", headers=auth_header(owner)
    )
    assert deleted.status_code == 204
    assert (
        client.get(
            f"/api/v1/projects/{project['id']}", headers=auth_header(owner)
        ).status_code
        == 404
    )


def test_member_management(
    client, register, auth_header, create_project, add_member
):
    owner = register("owner")
    member = register("member")
    outsider = register("outsider")
    project = create_project(owner)

    added = add_member(project["id"], owner, member["user"]["email"])
    assert added["user"]["username"] == "member"

    duplicate = client.post(
        f"/api/v1/projects/{project['id']}/members",
        json={"email": member["user"]["email"]},
        headers=auth_header(owner),
    )
    assert duplicate.status_code == 409

    missing_user = client.post(
        f"/api/v1/projects/{project['id']}/members",
        json={"email": "nobody@example.com"},
        headers=auth_header(owner),
    )
    assert missing_user.status_code == 404

    forbidden = client.post(
        f"/api/v1/projects/{project['id']}/members",
        json={"email": outsider["user"]["email"]},
        headers=auth_header(member),
    )
    assert forbidden.status_code == 403

    members = client.get(
        f"/api/v1/projects/{project['id']}/members", headers=auth_header(owner)
    ).json()["items"]
    assert len(members) == 2

    removed = client.delete(
        f"/api/v1/projects/{project['id']}/members/{member['user']['id']}",
        headers=auth_header(owner),
    )
    assert removed.status_code == 204

    assert (
        client.get(
            f"/api/v1/projects/{project['id']}", headers=auth_header(member)
        ).status_code
        == 403
    )


def test_owner_cannot_be_removed(client, register, auth_header, create_project):
    owner = register("owner")
    project = create_project(owner)
    response = client.delete(
        f"/api/v1/projects/{project['id']}/members/{owner['user']['id']}",
        headers=auth_header(owner),
    )
    assert response.status_code == 422
