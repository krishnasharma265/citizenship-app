from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from test_content import IMPORT, confirmed_import
from test_content import sample as sample
from test_content import staff as staff

from citizenpath.modules.administration import persistence


def test_legal_admin(
    client: TestClient,
    staff: dict[str, dict[str, str]],
    sample: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    editor, reviewer = staff["editor"], staff["reviewer"]
    src, guide = sample["items"][1], sample["items"][9]
    today = datetime.now(UTC).date()
    path = "admin/legal"

    def save(doc: dict[str, Any]) -> Any:
        return client.post(IMPORT, headers=editor, json=dict(schema_version=1, items=[doc]))

    def act(rid: str, cmd: str, v: int) -> Any:
        return client.post(
            "admin/content/" + rid + "/actions",
            headers=editor if cmd == "submit" else reviewer,
            json=dict(
                action=cmd,
                reason="test",
                version=v,
                bilingual=cmd == "approve",
                comment="Test only",
            ),
        )

    def publish(doc: dict[str, Any]) -> str:
        rid = str(save(doc).json()["items"][0]["id"])
        for v, cmd in enumerate(["submit", "approve", "publish"], 1):
            assert act(rid, cmd, v).status_code == 200
        return rid

    for url in (
        "javascript:alert(1)",
        "http://www.canada.ca/",
        "https://www.canada.ca.evil.com",
        "https://www.canada.ca@localhost",
        "https://127.0.0.1",
        "https://www.canada.ca/\nfoo",
        "https://www.canada.ca\\@evil.org",
    ):
        assert save(dict(src, url=url)).status_code == 422
    assert save(dict(src, locator="<script>")).status_code == 422
    assert save(dict(guide, disclaimer={"en": "Test"})).status_code == 422
    for role in ("auditor", "learner"):
        assert client.get(path, headers=staff[role], params=dict(kind="source")).status_code == 403
    for n, changes in enumerate(
        [
            dict(classification="proposed"),
            dict(classification="historical"),
            dict(classification="legislation"),
            dict(evidence=None),
            dict(evidence=dict(verification_record="test")),
        ],
        1,
    ):
        assert isinstance(changes, dict)
        rid = save(dict(src, revision=n) | changes).json()["items"][0]["id"]
        assert act(rid, "submit", 1).status_code == 200
        assert act(rid, "approve", 2).status_code == 409
    source = publish(
        dict(
            src,
            revision=6,
            effective_from=str(today),
            effective_until=str(today + timedelta(days=1)),
        )
    )
    guide["sources"][0]["revision"] = 6
    publish(guide)
    rule = {
        k: guide[k]
        for k in ("sources", "reuse", "rights_record", "evidence", "verified_on", "review_due")
    }
    rule.update(
        kind="rule",
        statement=guide["title"],
        key=src["key"] + "-rule",
        legal_reference="test",
        effective_from=str(today),
        revision=1,
    )
    publish(rule)
    assert save(dict(rule, statement={"en": "test"}, revision=2)).status_code == 422
    params = dict(kind="source", search=src["key"], classification="administrative", status="due")

    def status() -> str:
        return str(client.get(path, headers=editor, params=params).json()["items"][0]["status"])

    assert status() == "verified"
    impact = path + "/" + source + "/impact"
    assert client.get(impact, headers=staff["learner"]).status_code == 403
    assert len(client.get(impact, headers=reviewer).json()["items"]) == 2
    with monkeypatch.context() as m:
        m.setattr(persistence, "today_utc", lambda: today + timedelta(days=1))
        assert status() == "expired"
        assert (
            len(client.get(impact, headers=editor, params=dict(affected=True)).json()["items"]) == 2
        )
    assert act(source, "withdraw", 4).status_code == 200
    affected = client.get(
        path, headers=reviewer, params=dict(kind="rule", key=rule["key"], status="affected")
    ).json()
    assert affected["items"][0]["revision"] == 1
    assert client.get("guidance/" + guide["key"]).status_code == 404
    assert len(client.get(impact, headers=editor, params=dict(affected=True)).json()["items"]) == 2
    assert save(dict(src, revision=6, locator="changed")).status_code == 409

    def edit(i: int) -> int:
        return int(save(dict(src, revision=7, locator=str(i))).status_code)

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(edit, [1, 2])) == [200, 409]
    history = client.get("admin/reviews/" + source, headers=editor).json()["history"]
    assert [h["action"] for h in history] == ["draft", "submit", "approve", "publish", "withdraw"]


def test_legacy_source_requires_new_evidence(
    client: TestClient, staff: dict[str, dict[str, str]], sample: dict[str, Any]
) -> None:
    source = sample["items"][1]
    del source["evidence"], source["classification"]
    guide = sample["items"][9]
    items = confirmed_import(
        client, staff["editor"], dict(schema_version=1, items=[source, guide])
    ).json()["items"]
    for item in items:
        details = client.get("admin/reviews/" + item["id"], headers=staff["reviewer"]).json()
        assert details["document"]["key"] == item["key"]
        assert (
            "missing_usage_terms" if item == items[0] else "source_reverification_required"
        ) in details["blockers"]
