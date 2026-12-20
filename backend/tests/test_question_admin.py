from concurrent.futures import ThreadPoolExecutor
from typing import Any

from fastapi.testclient import TestClient
from test_content import IMPORT
from test_content import sample as sample
from test_content import staff as staff
from test_examinations import Roles, headers, start
from test_examinations import pool as pool

type Data = dict[str, Any]


def test_inventory(client: TestClient, staff: Roles, pool: dict[str, Data], sample: Data) -> None:
    path = "admin/questions"
    editor = staff["editor"]
    docs = sample["items"]
    query = dict(pool="mock", chapter=docs[2]["key"], topic=docs[3]["key"], limit=2)
    for role in ("learner", "auditor"):
        for endpoint in (path, "admin/specifications"):
            assert client.get(endpoint, headers=staff[role], params=query).status_code == 403
    assert client.get(path, params=query).status_code == 401
    page = client.get(path, headers=editor, params=query).json()
    assert page["total"] == page["eligible"] == 21 and page["more"]
    assert page["chapters"] == page["topics"] == 1
    assert page["languages"] == {"en": 21, "fr": 21}
    assert page["eligible_formats"] == {"true_false": 21}
    assert len(page["items"]) == 2 and all(pool[x["id"]]["pool"] == "mock" for x in page["items"])
    assert "correct" not in str(page) and "explanation" not in str(page)
    filtered = client.get(
        path,
        headers=staff["reviewer"],
        params=query | dict(search="Essai", format="true_false", state="published"),
    ).json()
    assert filtered["total"] == 20
    assert (
        client.get(path, headers=editor, params=query | dict(pool="practice")).json()["total"] == 1
    )
    q = docs[7]
    post = dict(schema_version=1, items=[dict(q, revision=2, pool="mock")])
    assert client.post(IMPORT, headers=editor, json=post).status_code == 409
    invalid: list[Data] = [
        dict(correct="missing"),
        dict(options=[q["options"][0]] * 2),
        dict(explanation=dict(en="x", fr=" ")),
        dict(prompt=dict(en="<img>", fr="test")),
        dict(sources=[]),
        dict(format="true_false"),
        dict(concepts=q["sources"]),
    ]
    for bad in invalid:
        post["items"] = [dict(q, revision=2) | bad]
        assert client.post(IMPORT, headers=editor, json=post).status_code == 422

    def edit(i: int) -> int:
        d = dict(q, revision=2, position=i)
        return int(
            client.post(IMPORT, headers=editor, json=dict(schema_version=1, items=[d])).status_code
        )

    with ThreadPoolExecutor(2) as t:
        assert sorted(t.map(edit, [4, 5])) == [200, 409]
    history = client.get(path, headers=editor, params=dict(key=q["key"], pool="practice")).json()
    assert [i["state"] for i in history["items"]] == ["draft", "published"]
    assert history["eligible"] == 1
    assert (
        client.get(
            "admin/content/" + history["items"][0]["id"], headers=staff["learner"]
        ).status_code
        == 403
    )


def test_proposals(client: TestClient, staff: Roles, pool: dict[str, Data], sample: Data) -> None:
    before = start(client, headers(staff))
    editor = staff["editor"]
    path = "admin/specifications"
    overview = client.get(path, headers=editor).json()
    base = overview["baseline"]
    assert base["revision"] == 1 and base["count"] == 20
    n = overview["latest"] + 1
    doc = dict(
        kind="specification",
        revision=n,
        key="canada-mock",
        count=10,
        threshold=8,
        duration_seconds=1200,
        formats=["true_false"],
        languages=["fr"],
        policy=base["policy"],
        effective_from=base["effective_from"],
        sources=sample["items"][8]["sources"],
        review_due=sample["items"][8]["review_due"],
    )

    def save(**changes: Any) -> Any:
        return client.post(
            IMPORT, headers=editor, json=dict(schema_version=1, items=[doc | changes])
        )

    invalid: list[Data] = [
        dict(count=0),
        dict(duration_seconds=-1),
        dict(threshold=11),
        dict(languages=[]),
        dict(formats=["unsupported"]),
        dict(policy="practice"),
        dict(sources=[]),
        dict(languages=["fr", "fr"]),
        dict(effective_until=base["effective_from"]),
    ]
    for bad in invalid:
        assert save(**bad).status_code == 422

    def action(rid: str, role: str, command: str, v: int) -> Any:
        return client.post(
            f"admin/content/{rid}/actions",
            headers=staff[role],
            json=dict(action=command, reason="test", version=v),
        )

    first = save(count=1000000).json()["items"][0]["id"]
    assert action(first, "editor", "submit", 1).json()["code"] == "insufficient_mock_inventory"
    assert save().status_code == 409
    result = save(revision=n + 1)
    second = result.json()["items"][0]["id"]
    assert action(second, "editor", "submit", 1).status_code == 200
    assert action(second, "editor", "submit", 1).status_code == 412
    assert action(second, "editor", "approve", 2).status_code == 403
    assert (
        action(second, "reviewer", "approve", 2).json()["code"]
        == "specification_activation_disabled"
    )
    revisions = client.get(path, headers=editor).json()
    assert revisions["baseline"] == base and revisions["latest"] == n + 1
    assert [i["state"] for i in revisions["items"][:2]] == ["in_review", "draft"]
    after = client.get("attempts/" + before["id"], headers=staff["learner"]).json()
    assert after["questions"] == before["questions"] and "correct" not in str(after)
    assert client.get("attempts", headers=staff["learner"]).json()["specification"]["revision"] == 1
    events: list[Data] = []
    cursor = 0
    while batch := client.get(
        "admin/audit", params={"after": cursor}, headers=staff["auditor"]
    ).json():
        cursor = batch[-1]["id"]
        events.extend(e for e in batch if e["release"] in {first, second})
    assert [e["outcome"] for e in events] == ["draft", "draft", "in_review"]
    assert events[1]["request_id"] == result.headers["x-request-id"]
