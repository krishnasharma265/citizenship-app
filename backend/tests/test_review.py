from concurrent.futures import ThreadPoolExecutor
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import event
from test_content import IMPORT
from test_content import sample as sample
from test_content import staff as staff

from citizenpath.modules.administration.models import Audit


def test_review(
    client: TestClient, staff: dict[str, dict[str, str]], sample: dict[str, Any]
) -> None:
    editor = staff["editor"]
    reviewer = staff["reviewer"]
    source = sample["items"][0]

    def create(n: int) -> str:
        return str(
            client.post(
                IMPORT,
                headers=editor,
                json=dict(schema_version=1, items=[dict(source, revision=n)]),
            ).json()["items"][0]["id"]
        )

    rid = create(1)

    def act(action: str, version: int, role: str = "reviewer", **fields: Any) -> Any:
        return client.post(
            "admin/content/" + rid + "/actions",
            headers=staff[role],
            json=dict(action=action, version=version, reason="evidence_check", **fields),
        )

    def detail() -> Any:
        return client.get("admin/reviews/" + rid, headers=editor).json()

    for role in ("auditor", "learner"):
        for path in ("admin/reviews", "admin/reviews/" + rid):
            assert client.get(path, headers=staff[role]).status_code == 403
    assert act("submit", 1, "editor").status_code == 200
    page = client.get(
        "admin/reviews",
        headers=reviewer,
        params=dict(language="fr", state="in_review", kind="source", search=source["key"]),
    ).json()
    assert [i["id"] for i in page["items"]] == [rid]
    assert act("publish", 2).status_code == 409
    assert act("approve", 2).status_code == 422
    assert act("comment", 2, comment="<script>").status_code == 422
    assert act("comment", 2, comment="Check the locator").status_code == 200
    with ThreadPoolExecutor(2) as pool:
        assert sorted(
            pool.map(lambda _: act("approve", 3, bilingual=True).status_code, range(2))
        ) == [200, 412]
    assert detail()["state"] == "approved"
    assert act("publish", 4, "editor").status_code == 403

    def fail(*args: object) -> None:
        raise RuntimeError("rollback")

    event.listen(Audit, "before_insert", fail)
    try:
        assert act("publish", 4).status_code == 500
    finally:
        event.remove(Audit, "before_insert", fail)
    assert detail()["state"] == "approved"
    newer = create(2)
    assert act("publish", 4).json()["code"] == "obsolete_revision"
    assert act("reject", 4).status_code == 200
    reference = "references/" + source["key"]
    for revision in (1, 2):  # Rejected and draft revisions must both stay hidden.
        assert client.get(reference, params={"revision": revision}).status_code == 404
    rid = newer
    assert detail()["previous"]["revision"] == 1
    assert act("submit", 1, "editor").status_code == 200
    assert act("correct", 2).status_code == 422
    assert act("correct", 2, comment="Update locator").status_code == 200
    assert detail()["history"][-1]["comment"] == "Update locator"
    rid = create(3)
    assert act("submit", 1, "editor").status_code == 200
    assert act("approve", 2, bilingual=True).status_code == 200
    assert act("publish", 3).status_code == 200
    assert [a["outcome"] for a in detail()["history"]] == [
        "draft",
        "in_review",
        "approved",
        "published",
    ]
    assert act("withdraw", 4).status_code == 422
    assert act("withdraw", 4, comment="Expired evidence").status_code == 200


def test_review_gates(
    client: TestClient, staff: dict[str, dict[str, str]], sample: dict[str, Any], monkeypatch: Any
) -> None:
    from datetime import UTC, datetime, timedelta

    from citizenpath.modules.administration import persistence

    today = datetime.now(UTC).date()
    editor = staff["editor"]
    reviewer = staff["reviewer"]
    doc = sample["items"][0]
    cases: list[tuple[dict[str, Any], str | None]] = [
        (dict(rights_record=None), "missing_license"),
        (dict(verified_on=None), "verification_outdated"),
        (dict(effective_from=str(today + timedelta(days=1))), "outside_effective_dates"),
        ({}, None),
    ]
    for i, (fields, issue) in enumerate(cases, 1):
        body = dict(schema_version=1, items=[dict(doc, revision=i) | fields])
        rid = client.post(IMPORT, headers=editor, json=body).json()["items"][0]["id"]
        path = "admin/content/" + rid + "/actions"
        assert (
            client.post(
                path, headers=editor, json=dict(action="submit", reason="review", version=1)
            ).status_code
            == 200
        )
        checks = client.get("admin/reviews/" + rid, headers=reviewer).json()["blockers"]
        result = client.post(
            path,
            headers=reviewer,
            json=dict(action="approve", bilingual=True, reason="check", version=2),
        )
        if issue:
            assert issue in checks and result.status_code == 409
        else:
            assert not checks and result.status_code == 200
            monkeypatch.setattr(persistence, "today_utc", lambda: today + timedelta(days=1))
            assert (
                client.post(
                    path, headers=reviewer, json=dict(action="publish", reason="check", version=3)
                ).status_code
                == 409
            )
    assert client.get(
        "admin/reviews", headers=reviewer, params=dict(language="fr", search=doc["key"], limit=1)
    ).json()["more"]
