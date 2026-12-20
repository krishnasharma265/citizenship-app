from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from test_content import IMPORT
from test_content import sample as sample
from test_content import staff as staff

from citizenpath.modules.administration.imports import MAX_BYTES, decode
from citizenpath.modules.administration.models import ImportEvent
from citizenpath.modules.administration.public import Problem

type Data = dict[str, Any]
type Roles = dict[str, dict[str, str]]
PRE = "admin/imports/preview"
RUN = "admin/imports/execute"
PARAMS = dict(file_format="json", content_type="mixed", policy="create")
TEMPLATES = Path(__file__).parents[2] / "admin/public/import-v1"


@pytest.mark.parametrize(
    "raw,code",
    [
        (b"\xff", 422),
        (b"{}", 422),
        (b'{"schema_version":1,"items":[],"items":[]}', 422),
        (b'{"schema_version":1,"items":[' + b"{}," * 500 + b"{}]}", 413),
        (b"x" * (MAX_BYTES + 1), 413),
    ],
    ids=["encoding", "schema", "duplicate", "rows", "size"],
)
def test_file_bounds(raw: bytes, code: int) -> None:
    with pytest.raises(Problem) as exc:
        decode(raw, "json")
    assert exc.value.status == code


def test_bulk_validation(client: TestClient, staff: Roles, sample: Data) -> None:
    editor = staff["editor"]

    def preview(*items: Data) -> Data:
        return dict(
            client.post(
                PRE, headers=editor, params=PARAMS, json=dict(schema_version=1, items=items)
            ).json()
        )

    src = sample["items"][0]
    q = sample["items"][7]
    for role in ("learner", "reviewer", "auditor"):
        assert client.post(PRE, params=PARAMS, headers=staff[role], json=sample).status_code == 403
        assert client.get("admin/imports", headers=staff[role]).status_code == 403
    assert (
        client.post(IMPORT, headers=editor, json=sample).json()["code"]
        == "bulk_confirmation_required"
    )
    assert client.post(RUN, params=PARAMS, json=sample, headers=editor).status_code == 422
    assert client.post(PRE, params=PARAMS, headers=editor, content=b"data").status_code == 415
    assert (
        client.post(
            PRE,
            params=PARAMS,
            headers=editor | {"Content-Type": "application/json"},
            content=b"x" * (MAX_BYTES + 1),
        ).status_code
        == 413
    )
    assert preview(src, src)["duplicates"] == 2
    assert preview(q)["missing"] > 0
    for bad in [
        dict(src, title={"en": "test"}),
        dict(src, url="javascript:alert(1)"),
        dict(src, locator="<img>"),
        dict(q, correct="missing"),
        dict(src, reuse="prohibited"),
        dict(src, effective_until="2020-01-01"),
        dict(src, kind="specification"),
    ]:
        result = preview(bad)
        assert result["invalid"] == 1 and result["records"][0]["errors"]
    assert (
        client.post(
            PRE,
            params=PARAMS | dict(content_type="mock"),
            headers=editor,
            json=dict(schema_version=1, items=[q]),
        ).json()["invalid"]
        == 1
    )


def test_bulk_csv(
    client: TestClient, staff: Roles, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    suffix = uuid4().hex[:8]
    raw = (TEMPLATES / "example.csv").read_bytes()
    assert decode(raw, "csv") == decode((TEMPLATES / "example.json").read_bytes(), "json")
    raw = raw.replace(b"example-", suffix.encode() + b"-")
    headers = staff["editor"] | {"Content-Type": "text/csv"}
    params = PARAMS | dict(file_format="csv")
    bad = client.post(PRE, params=params, headers=headers, content=raw + b"1,broken\n").json()
    assert bad["invalid"] == 1
    r = client.post(PRE, params=params, headers=headers, content=raw).json()
    assert r["valid"] == 10 and r["warnings"] >= 10
    params["confirmation"] = r["id"]
    final = client.post(RUN, params=params, headers=headers, content=raw).json()
    assert final["outcome"] == "completed" and len(final["items"]) == 10
    assert not list(tmp_path.iterdir())
    source = final["items"][0]["id"]
    for v, cmd in enumerate(["submit", "approve"], 1):
        res = client.post(
            "admin/content/" + source + "/actions",
            headers=staff["editor" if v == 1 else "reviewer"],
            json=dict(action=cmd, version=v, bilingual=True, reason="test"),
        )
        assert res.status_code == (200 if v == 1 else 409)


def test_bulk_execution(client: TestClient, staff: Roles, sample: Data) -> None:
    editor = staff["editor"]
    sample["items"].reverse()
    key = sample["items"][-1]["key"]

    def preview() -> Data:
        return dict(client.post(PRE, params=PARAMS, headers=editor, json=sample).json())

    def run(uid: str) -> Any:
        return client.post(RUN, params=PARAMS | dict(confirmation=uid), headers=editor, json=sample)

    def current() -> Any:
        return client.get(
            "admin/legal", params=dict(kind="source", key=key), headers=editor
        ).json()["items"]

    p = preview()
    assert p["creations"] == 10 and not current()
    uid = p["id"]
    assert (
        client.post(
            RUN, params=PARAMS | dict(confirmation=uid, policy="skip"), headers=editor, json=sample
        ).status_code
        == 409
    )
    sample["items"][-1]["locator"] = "new"
    assert run(uid).status_code == 409
    sample["items"][-1]["locator"] = "newer"
    uid = preview()["id"]
    stale = preview()["id"]

    def fail(*args: object) -> None:
        raise RuntimeError("receipt failure")

    event.listen(ImportEvent, "before_insert", fail)
    try:
        assert run(uid).status_code == 500
    finally:
        event.remove(ImportEvent, "before_insert", fail)
    assert not current()
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(run, [uid, uid]))
    first = results[0].json()
    assert first == results[1].json() and first["outcome"] == "completed"
    assert len(current()) == 1 and current()[0]["state"] == "draft"
    assert run(stale).json()["outcome"] == "stale"
    assert preview()["invalid"] == 10
    history = client.get("admin/imports", headers=editor).json()["items"]
    assert [e for e in history if e["outcome"] == "completed"] == [first]
    assert first["request_id"] in [r.headers["X-Request-ID"] for r in results]
    q = next(x for x in sample["items"] if x["kind"] == "question")
    q["pool"] = "mock" if q["pool"] == "practice" else "practice"
    r = client.post(PRE, params=PARAMS | dict(policy="skip"), headers=editor, json=sample).json()
    assert r["invalid"] == 1


def test_bulk_revision(client: TestClient, staff: Roles, sample: Data) -> None:
    from test_content import confirmed_import

    editor = staff["editor"]
    src = sample["items"][0]
    body = dict(schema_version=1, items=[src])
    assert (
        client.post(
            PRE, headers=editor | {"Origin": "https://invalid.example"}, params=PARAMS, json=body
        ).status_code
        == 403
    )
    assert (
        client.post(
            PRE, headers=editor | {"X-CSRF-Token": "invalid"}, params=PARAMS, json=body
        ).status_code
        == 403
    )
    first = confirmed_import(client, editor, body).json()["items"][0]["id"]
    for v, cmd in enumerate(("submit", "approve", "publish"), 1):
        result = client.post(
            "admin/content/" + first + "/actions",
            headers=editor if v == 1 else staff["reviewer"],
            json=dict(action=cmd, version=v, reason="test", bilingual=v == 2),
        )
        assert result.status_code == 200
    updated = dict(src, revision=2, locator="Replacement only")
    r = confirmed_import(client, editor, dict(schema_version=1, items=[updated])).json()
    assert r["revisions"] == 1 and r["creations"] == 0
    new = client.get("admin/reviews/" + r["items"][0]["id"], headers=editor).json()
    original = client.get("admin/reviews/" + first, headers=editor).json()
    assert new["state"] == "draft" and new["reviewer"] is None
    assert original["state"] == "published" and original["document"]["locator"] == src["locator"]
