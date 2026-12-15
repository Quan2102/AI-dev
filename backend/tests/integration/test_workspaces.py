from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.conftest import User


def create(user: User, title: str = "Mật mã học") -> str:
    response = user.post("/workspaces", json={"title": title})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_a_new_account_has_no_workspaces(an: User):
    assert an.get("/workspaces").json() == {"items": [], "next_cursor": None}


def test_create_rename_list_and_delete(an: User):
    workspace_id = create(an, "  Mật mã học  ")
    assert an.get(f"/workspaces/{workspace_id}").json()["title"] == "Mật mã học"
    renamed = an.patch(f"/workspaces/{workspace_id}", json={"title": "An toàn thông tin"})
    assert renamed.json()["title"] == "An toàn thông tin"
    assert [item["id"] for item in an.get("/workspaces").json()["items"]] == [workspace_id]
    assert an.delete(f"/workspaces/{workspace_id}").status_code == 204
    assert an.get(f"/workspaces/{workspace_id}").status_code == 404


@pytest.mark.parametrize("title", ["", "   ", "x" * 121, None])
def test_invalid_titles_are_rejected(an: User, title: str | None):
    assert an.post("/workspaces", json={"title": title}).status_code == 422


def test_the_fourth_workspace_is_rejected_even_when_created_concurrently(an: User):
    with ThreadPoolExecutor(8) as pool:
        responses = list(
            pool.map(lambda n: an.post("/workspaces", json={"title": f"W{n}"}), range(8))
        )
    assert sorted(response.status_code for response in responses) == [201] * 3 + [409] * 5
    assert {r.json()["code"] for r in responses if r.status_code == 409} == {"limit_reached"}


def test_another_learner_sees_404_everywhere(an: User, binh: User):
    workspace_id = create(an)
    path = f"/workspaces/{workspace_id}"
    missing = binh.get(f"/workspaces/{uuid4()}").json()
    for response in (
        binh.get(path),
        binh.patch(path, json={"title": "stolen"}),
        binh.delete(path),
    ):
        assert response.status_code == 404
        # The same answer as for an ID that never existed.
        assert {**response.json(), "request_id": ""} == {**missing, "request_id": ""}
    assert binh.get("/workspaces").json()["items"] == []
    assert an.get(path).json()["title"] == "Mật mã học"


def test_lists_are_paginated_newest_first(an: User):
    ids = [create(an, f"W{n}") for n in range(3)]
    first = an.get("/workspaces", params={"limit": 2}).json()
    second = an.get("/workspaces", params={"limit": 2, "cursor": first["next_cursor"]}).json()
    assert [item["id"] for item in first["items"] + second["items"]] == ids[::-1]
    assert second["next_cursor"] is None
    assert an.get("/workspaces", params={"cursor": "garbage"}).status_code == 422


def test_workspace_routes_require_sign_in(client: TestClient):
    assert client.get("/api/v1/workspaces").status_code == 401


@pytest.mark.parametrize("path", ["/workspaces", "/workspaces/{id}/conversations"])
def test_a_character_that_the_database_cannot_store_is_rejected(an: User, path: str):
    workspace_id = an.post("/workspaces", json={"title": "Mật mã"}).json()["id"]
    response = an.post(path.format(id=workspace_id), json={"title": "a\x00b"})
    assert response.status_code == 422
