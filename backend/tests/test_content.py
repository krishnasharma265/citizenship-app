import ast
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from citizenpath.bootstrap import catalog
from citizenpath.import_content import load_bundle
from citizenpath.modules.administration import persistence
from citizenpath.modules.administration.models import Audit
from citizenpath.modules.administration.public import Bundle, Problem, transition
from citizenpath.modules.authentication.crypto import Crypto
from citizenpath.modules.authentication.models import Credential, Session
from citizenpath.modules.users.persistence import Account
from citizenpath.settings import Settings

ROOT = Path(__file__).parents[1]
DEMO = ROOT / "content/canada.demo.json"


def test_demo_and_schema() -> None:
    bundle = load_bundle(DEMO)
    assert len(bundle.items) == 10
    assert all(i.reuse == "pending" and i.verified_on is None for i in bundle.items)
    assert Bundle.model_json_schema() == json.loads(
        (DEMO.parent / "bundle.schema.json").read_text()
    )


@pytest.mark.parametrize(
    "issue",
    [
        "duplicate",
        "answer",
        "options",
        "translation",
        "tf",
        "source",
        "html",
        "injection",
        "deadline",
    ],
)
def test_invalid(issue: str) -> None:
    doc = json.loads(DEMO.read_text())
    items = doc["items"]
    match issue:
        case "duplicate":
            items.append(items[1])
        case "answer":
            items[7]["correct"] = "missing"
        case "options":
            items[7]["options"].append(items[7]["options"][0])
        case "translation":
            items[7]["options"][0]["label"]["fr"] = "   "
        case "tf":
            items[8]["options"][0]["label"]["en"] = "No"
        case "source":
            items[0]["url"] = "https://www.canada.ca.evil.org/x"
        case "html":
            items[6]["body"]["en"] = "<script>"
        case "injection":
            items[6]["state"] = "published"
        case "deadline":
            items[0]["verified_on"] = items[0]["review_due"]
    with pytest.raises(ValidationError):
        Bundle.model_validate(doc)


def test_separation() -> None:
    uid = uuid4()
    with pytest.raises(Problem, match="independent_review"):
        transition(uid, uid, "in_review", "approve")


def test_module_edges() -> None:
    modules = ROOT / "src/citizenpath/modules"
    for owner in (
        "legal_content",
        "questions",
        "progress",
        "examinations",
        "learning",
        "citizenship_guidance",
        "administration",
    ):
        for path in (modules / owner).glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                elif isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                else:
                    continue
                for name in names:
                    if path.name == "public.py" or (
                        (owner, path.name)
                        in {
                            ("examinations", "service.py"),
                            ("progress", "analytics.py"),
                            ("learning", "completion.py"),
                        }
                    ):
                        assert not name.startswith(
                            ("fastapi", "sqlalchemy", "citizenpath.infrastructure")
                        )
                    if name.startswith("citizenpath.modules."):
                        target = name.split(".")[2]
                        if target != owner:
                            assert name.endswith(".public")
                            assert (
                                owner == "administration"
                                or target == "legal_content"
                                or (owner, target) == ("questions", "progress")
                                or (owner, target) == ("learning", "progress")
                                or (owner == "examinations" and target in {"questions", "progress"})
                            )


@pytest.fixture
def sample() -> dict[str, Any]:
    doc: dict[str, Any] = json.loads(DEMO.read_text())
    prefix = "k" + uuid4().hex[:10] + "-"
    now = datetime.now(UTC).date()
    for item in doc["items"]:
        if item["kind"] in ("source", "guide"):
            item["evidence"] = dict(
                verification_record="test", attribution="test", restrictions="isolated"
            )
            if item["kind"] == "source":
                item["classification"] = "administrative"
            else:
                item["category"] = "application"
        item["key"] = prefix + item["key"]
        item.update(
            reuse="licensed",
            rights_record="synthetic test fixture",
            verified_on=now.isoformat(),
            review_due=(now + timedelta(days=20)).isoformat(),
        )
        for field in ("sources", "prerequisites", "concepts"):
            for ref in item.get(field, []):
                ref["key"] = prefix + ref["key"]
        for field in ("chapter", "topic"):
            if field in item:
                item[field]["key"] = prefix + item[field]["key"]
    doc["items"][0]["review_due"] = (now + timedelta(days=1)).isoformat()
    return doc


@pytest.fixture
def staff(client: TestClient, config: Settings) -> dict[str, dict[str, str]]:
    return seed_sessions(client, config)


def seed_sessions(
    client: TestClient,
    config: Settings,
    roles: tuple[str, ...] = ("learner", "editor", "reviewer", "auditor"),
) -> dict[str, dict[str, str]]:
    assert isinstance(client.app, FastAPI)
    work = client.app.state.unit_of_work

    async def seed() -> dict[str, dict[str, str]]:
        headers = {}
        now = datetime.now(UTC)
        async with work() as tx:
            for role in roles:
                uid, sid = uuid4(), uuid4()
                tx.session.add(Account(id=uid, locale="en", status="active"))
                await tx.session.flush()
                tx.session.add(
                    Credential(
                        user_id=uid,
                        email=f"{uid}@example.org",
                        password_hash="disabled",
                        role=role,
                        verified_at=now,
                    )
                )
                tx.session.add(
                    Session(
                        id=sid,
                        user_id=uid,
                        created=now,
                        role=role,
                        expires=now + timedelta(hours=1),
                        idle_until=now + timedelta(hours=1),
                    )
                )
                headers[role] = {"Authorization": "Bearer " + Crypto(config).issue(uid, sid)}
            await tx.commit()
        return headers

    assert client.portal
    return client.portal.call(seed)


IMPORT = "admin/content/import"


def confirmed_import(
    client: TestClient, headers: dict[str, str], body: dict[str, Any], policy: str = "revise"
) -> Any:
    params = dict(file_format="json", content_type="mixed", policy=policy)
    preview = client.post("admin/imports/preview", params=params, headers=headers, json=body)
    assert preview.status_code == 200 and preview.json()["outcome"] == "validated", preview.text[
        :500
    ]
    return client.post(
        "admin/imports/execute",
        params=params | dict(confirmation=preview.json()["id"]),
        headers=headers,
        json=body,
    )


def test_import(
    client: TestClient, staff: dict[str, dict[str, str]], sample: dict[str, Any]
) -> None:
    assert client.post(IMPORT, json=sample).status_code == 401
    assert client.post(IMPORT, json=sample, headers=staff["learner"]).status_code == 403
    editor = staff["editor"]
    assert client.post(IMPORT + "?dry_run=true", headers=editor, json=sample).status_code == 200
    items = sample["items"]
    saved = items[-1]["sources"][0]["key"]
    items[-1]["sources"][0]["key"] = "absent"
    bad = client.post(IMPORT + "?dry_run=true", json=sample, headers=editor)
    assert bad.status_code == 422 and bad.json()["code"] == "invalid_reference"
    items[-1]["sources"][0]["key"] = saved
    items[4]["prerequisites"] = [{"key": items[5]["key"], "revision": 1}]
    assert (
        client.post(IMPORT + "?dry_run=true", json=sample, headers=editor).json()["code"]
        == "prerequisite_cycle"
    )
    del items[4]["prerequisites"]
    items[0]["reuse"] = "pending"
    first = confirmed_import(client, editor, sample).json()["items"]
    assert all(i["result"] == "created" for i in first)
    second = confirmed_import(client, editor, sample, "skip").json()
    assert second["skipped"] == len(first) and second["items"] == []
    assert client.get("admin/content/" + first[0]["id"], headers=editor).json()["version"] == 1
    path = f"admin/content/{first[0]['id']}/actions"
    assert (
        client.post(
            path, json={"version": 1, "action": "submit", "reason": "review"}, headers=editor
        ).status_code
        == 200
    )
    result = client.post(
        path,
        json={"version": 2, "action": "approve", "reason": "checked"},
        headers=staff["reviewer"],
    )
    assert result.json()["code"] == "verification_or_rights_missing"


def test_publication(
    client: TestClient,
    staff: dict[str, dict[str, str]],
    sample: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c = client
    items = sample["items"]
    ids = [d["id"] for d in confirmed_import(c, staff["editor"], sample).json()["items"]]

    def act(index: int, action: str, version: int, role: str = "reviewer") -> int:
        response = c.post(
            f"admin/content/{ids[index]}/actions",
            headers=staff[role],
            json={
                "action": action,
                "bilingual": action == "approve",
                "comment": "Withdraw test source" if action == "withdraw" else None,
                "version": version,
                "reason": "checked",
            },
        )
        return int(response.status_code)

    path = "lessons/" + items[6]["key"]
    assert c.get(path).status_code == 404
    assert c.get("admin/content/" + ids[7], headers=staff["learner"]).status_code == 403
    for i in range(len(ids)):
        assert act(i, "submit", 1, "editor") == 200
    assert act(2, "approve", 2) == 409
    assert act(0, "approve", 2, "editor") == 403
    assert act(0, "approve", 1) == 412
    for i in range(len(ids)):
        assert act(i, "approve", 2) == 200
        assert act(i, "publish", 3) == 200
    assert c.get(path + "?locale=fr").json()["body"] == items[6]["body"]["fr"]
    assert c.get("learning/topic?parent=" + items[2]["key"]).json()[0]["key"] == items[3]["key"]
    assert c.get("guidance/" + items[9]["key"]).json()["steps"][0]["handoff"] == items[1]["url"]
    ref = "references/" + items[0]["key"] + "?revision=1"
    assert c.get(ref).json()["url"] == items[0]["url"]
    selection = "practice/items?concept=" + items[5]["key"]
    question = c.get(selection + "&pool=mock").json()[0]
    assert set(question) == {"id", "prompt", "format", "options"}
    assert question["id"] == ids[7]
    for o in question["options"]:
        assert set(o) == {"id", "label"} and UUID(o["id"])
    assert isinstance(c.app, FastAPI)
    work = c.app.state.unit_of_work

    async def inspect() -> None:
        async with work() as tx:
            service = catalog(tx)
            mock = await service.select_questions("mock", "fr", 10, items[4]["key"])
            assert len(mock) == 1 and str(mock[0]["id"]) == ids[8] and "correct" not in mock[0]
            assert await service.select_questions("practice", "fr", 10, items[4]["key"]) == []
        with pytest.raises(DBAPIError, match="immutable publication"):
            async with work() as tx:
                await tx.session.execute(
                    text(
                        "UPDATE questions_question_revision SET document='{}' WHERE release_id=:id"
                    ),
                    {"id": UUID(ids[7])},
                )

    assert c.portal
    c.portal.call(inspect)
    items[7]["correct"] = "a"
    assert c.post(IMPORT + "?dry_run=true", json=sample, headers=staff["editor"]).status_code == 409
    with monkeypatch.context() as m:
        m.setattr(persistence, "today_utc", lambda: datetime.now(UTC).date() + timedelta(days=1))
        assert c.get(selection).json() == []
        assert c.get(path).status_code == 404
    assert act(0, "withdraw", 4) == 200
    assert c.get(ref).status_code == 404
    assert c.get(path).status_code == 404
    assert c.get(selection).json() == []
    assert c.get("admin/audit", headers=staff["auditor"]).json()
    assert c.get("admin/audit", headers=staff["editor"]).status_code == 403


def test_source_replacement(
    client: TestClient, staff: dict[str, dict[str, str]], sample: dict[str, Any]
) -> None:
    source = sample["items"][1]
    guide = sample["items"][9]

    def publish(items: list[dict[str, Any]]) -> None:
        response = confirmed_import(client, staff["editor"], dict(schema_version=1, items=items))
        assert response.status_code == 200
        for row in response.json()["items"]:
            url = f"admin/content/{row['id']}/actions"
            for version, role, action in (
                (1, "editor", "submit"),
                (2, "reviewer", "approve"),
                (3, "reviewer", "publish"),
            ):
                assert (
                    client.post(
                        url,
                        headers=staff[role],
                        json={
                            "version": version,
                            "action": action,
                            "bilingual": action == "approve",
                            "reason": "test",
                        },
                    ).status_code
                    == 200
                )

    publish([source, guide])
    path = "guidance/" + guide["key"]
    assert client.get(path).status_code == 200
    publish([source | {"revision": 2, "locator": "new locator"}])
    assert client.get(path).status_code == 404
    guide["sources"][0]["revision"] = 2
    publish([guide | {"revision": 2}])
    assert client.get(path).json()["revision"] == 2


def test_cli_duplicate_property(tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text('{"schema_version":1,"schema_version":1,"items":[]}')
    with pytest.raises(ValueError, match="Duplicate JSON"):
        load_bundle(path)


def test_rule_requires_effective_date(sample: dict[str, Any]) -> None:
    from citizenpath.modules.legal_content.public import Rule

    source = sample["items"][0]
    rule = Rule.model_validate(
        {
            "kind": "rule",
            "key": "synthetic",
            "revision": 1,
            "sources": [{"key": source["key"], "revision": 1}],
            "statement": {"en": "Test", "fr": "Test"},
            "legal_reference": "fixture",
            "verified_on": source["verified_on"],
            "review_due": source["review_due"],
            "rights_record": "test",
            "reuse": "original",
        }
    )
    assert not rule.cleared(datetime.now(UTC).date())


def test_lesson_expiry(
    client: TestClient,
    staff: dict[str, dict[str, str]],
    sample: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    items = sample["items"]
    items[6]["review_due"] = items[0]["review_due"]
    items[0]["review_due"] = items[1]["review_due"]
    results = confirmed_import(client, staff["editor"], sample).json()["items"]
    for entry in results[:7]:
        path = f"admin/content/{entry['id']}/actions"
        for version, role, action in (
            (1, "editor", "submit"),
            (2, "reviewer", "approve"),
            (3, "reviewer", "publish"),
        ):
            result = client.post(
                path,
                headers=staff[role],
                json={
                    "version": version,
                    "action": action,
                    "bilingual": action == "approve",
                    "reason": "test",
                },
            )
            assert result.status_code == 200
    lesson = "lessons/" + items[6]["key"]
    assert client.get(lesson).status_code == 200
    monkeypatch.setattr(
        persistence, "today_utc", lambda: datetime.now(UTC).date() + timedelta(days=1)
    )
    assert client.get(lesson).status_code == 404
    assert client.get("references/" + items[0]["key"] + "?revision=1").status_code == 200


def test_staff_context(client: TestClient, staff: dict[str, dict[str, str]]) -> None:
    assert client.get("admin/me").status_code == 401
    assert client.get("admin/me", headers=staff["learner"]).status_code == 403
    identities = set()
    for role, grant in (
        ("editor", "content:write"),
        ("reviewer", "content:approve"),
        ("auditor", "audit:read"),
    ):
        headers = staff[role]
        response = client.get("admin/me", headers=headers)
        assert response.status_code == 200
        view = response.json()
        assert view["role"] == role
        assert view["permissions"] == [grant, "sessions:manage"]
        assert view["user_id"] == client.get("me", headers=headers).json()["id"]
        identities.add(view["user_id"])
        sessions = client.get("auth/sessions", headers=headers).json()
        assert [s["id"] for s in sessions] == [view["session_id"]]
        assert client.get("admin/audit", headers=headers).status_code == (
            200 if role == "auditor" else 403
        )
        assert client.delete("auth/session", headers=headers).status_code == 204
        assert client.get("admin/me", headers=headers).status_code == 401
    assert len(identities) == 3


def test_learning_workspace(
    client: TestClient, staff: dict[str, dict[str, str]], sample: dict[str, Any]
) -> None:
    path = "admin/learning"
    editor = staff["editor"]
    params = dict(kind="chapter")
    assert client.get(path, params=params).status_code == 401
    for role in ("learner", "auditor"):
        assert client.get(path, params=params, headers=staff[role]).status_code == 403
    assert client.get(path + "?kind=question", headers=editor).status_code == 422
    items = sample["items"]
    items[4]["description"] = dict(en="Description", fr="Description française")
    items[2]["title"]["fr"] = "Unité " + items[2]["key"]
    created = confirmed_import(client, editor, sample)
    assert created.status_code == 200
    ids = created.json()["items"]
    for item in items[:7]:
        view = client.get(
            path, params=dict(kind=item["kind"], key=item["key"]), headers=staff["reviewer"]
        ).json()
        assert len(view["items"]) == 1 and not view["items"][0]["visible"]
    concept = client.get("admin/content/" + ids[4]["id"], headers=editor).json()
    assert concept["document"]["description"] == items[4]["description"]
    key = items[2]["key"]
    query = dict(kind="chapter", search="unité " + key, state="draft", limit=1)
    row = client.get(path, params=query, headers=editor).json()["items"][0]
    assert row["dependents"] == 1
    assert row["chapter"] is None
    action = "admin/content/" + row["id"] + "/actions"
    submit = client.post(
        action, headers=editor, json=dict(action="submit", version=1, reason="review")
    )
    assert submit.status_code == 200
    assert (
        client.post(
            action, headers=editor, json=dict(action="submit", version=1, reason="review")
        ).status_code
        == 412
    )
    next_doc = dict(items[2], revision=2, position=12)
    payload = dict(schema_version=1, items=[next_doc])
    assert client.post(IMPORT + "?dry_run=true", json=payload, headers=editor).status_code == 200
    assert not client.get(path, params=query, headers=editor).json()["items"]
    assert client.post(IMPORT, json=payload, headers=editor).status_code == 200
    history = dict(kind="chapter", key=key, limit=1)
    page = client.get(path, params=history, headers=editor).json()
    assert page["more"] and page["items"][0]["position"] == 12
    previous = client.get(path, params=history | dict(offset=1), headers=editor).json()["items"][0]
    exact = client.get(path, params=history | dict(revision=1), headers=editor).json()
    assert exact == {"items": [previous], "more": False}
    assert previous["state"] == "in_review" and previous["latest"] == 2
    assert previous["revision"] == 1 and previous["position"] != 12
    next_doc["position"] = 99
    assert client.post(IMPORT, json=payload, headers=editor).status_code == 409
    after = 0
    events: list[dict[str, Any]] = []
    while batch := client.get(
        "admin/audit", params=dict(after=after), headers=staff["auditor"]
    ).json():
        after = batch[-1]["id"]
        events.extend(r for r in batch if r["release"] == row["id"])
    assert [r["request_id"] for r in events] == [
        r.headers["X-Request-ID"] for r in (created, submit)
    ]
    assert [r["outcome"] for r in events] == ["draft", "in_review"]
    assert all(
        r["actor"] == row["author"] and r["key"] == key and r["revision"] == 1 for r in events
    )


def test_audit_failure_rolls_back_learning(
    client: TestClient,
    staff: dict[str, dict[str, str]],
    sample: dict[str, Any],
) -> None:
    from sqlalchemy import event

    headers = staff["editor"]
    key = sample["items"][2]["key"]

    def fail(*args: object) -> None:
        raise RuntimeError("audit insert failed")

    # Run the same failure path as a rejected append inside the unit of work.
    event.listen(Audit, "before_insert", fail)
    try:
        response = confirmed_import(client, headers, sample)
    finally:
        event.remove(Audit, "before_insert", fail)
    assert response.status_code == 500
    assert "audit insert failed" not in response.text
    assert client.get("admin/imports", headers=headers).json()["items"][0]["outcome"] == "failed"
    params = dict(kind="chapter", key=key)
    assert client.get("admin/learning", headers=headers, params=params).json()["items"] == []
