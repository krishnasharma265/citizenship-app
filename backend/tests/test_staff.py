from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event, insert, text, update
from sqlalchemy.exc import DBAPIError
from test_content import confirmed_import
from test_content import sample as sample
from test_content import staff as staff

from citizenpath.bootstrap import catalog
from citizenpath.infrastructure.reporting import cohort, dashboard
from citizenpath.modules.administration.management import csv_text
from citizenpath.modules.administration.models import StaffEvent
from citizenpath.modules.authentication.crypto import Crypto
from citizenpath.modules.authentication.models import Credential, Session
from citizenpath.modules.examinations.models import ExamRow
from citizenpath.modules.progress.models import Evidence
from citizenpath.modules.questions.models import PracticeSession
from citizenpath.modules.users.persistence import Account
from citizenpath.settings import Settings

type Roles = dict[str, dict[str, str]]
type Data = dict[str, Any]


@pytest.fixture
def admin(client: TestClient, config: Settings) -> dict[str, str]:
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work
    uid, sid = uuid4(), uuid4()
    now = datetime.now(UTC)

    async def seed() -> None:
        async with work() as tx:
            tx.session.add(Account(id=uid, status="active", locale="en"))
            await tx.session.flush()
            tx.session.add(
                Credential(
                    user_id=uid,
                    role="administrator",
                    email=f"{uid}@example.org",
                    verified_at=now,
                    password_hash="disabled",
                )
            )
            tx.session.add(
                Session(
                    id=sid,
                    user_id=uid,
                    role="administrator",
                    created=now,
                    expires=now + timedelta(hours=1),
                    idle_until=now + timedelta(hours=1),
                )
            )
            await tx.commit()

    client.portal.call(seed)
    return {"Authorization": "Bearer " + Crypto(config).issue(uid, sid)}


def test_access(client: TestClient, admin: dict[str, str], staff: Roles) -> None:
    own = client.get("admin/me", headers=admin).json()
    assert own["role"] == "administrator"
    assert client.get("admin/reviews", headers=admin).status_code == 403
    assert client.get("admin/imports", headers=admin).status_code == 403
    assert client.get("admin/analytics", headers=admin).status_code == 200
    for role in staff:
        for route in ("users", "analytics"):
            assert client.get("admin/" + route, headers=staff[role]).status_code == 403
    uid = client.get("me", headers=staff["learner"]).json()["id"]
    path = "admin/users/" + uid
    found = client.get(
        "admin/users", headers=admin, params=dict(search=uid, role="learner", verified=True)
    ).json()
    assert len(found["items"]) == 1
    assert not any(k in str(found) for k in ("password", "email", "token", "factor", "digest"))
    cmd = dict(action="suspend", version=1, reason="security_incident")
    assert client.post(path, headers=staff["reviewer"], json=cmd).status_code == 403
    assert client.post("admin/users/" + own["user_id"], headers=admin, json=cmd).status_code == 403
    assert (
        client.request("DELETE", "me", headers=admin, json=dict(password="invalid")).json()["code"]
        == "last_administrator"
    )
    assert (
        client.post(
            path, headers=admin, json=dict(cmd, action="role", role="administrator")
        ).status_code
        == 422
    )
    assert (
        client.post(path, headers=admin, json=dict(cmd, action="role", role="editor")).status_code
        == 403
    )
    assert (
        client.post(
            path, headers=admin, json=dict(cmd, action="revoke", session=own["session_id"])
        ).status_code
        == 404
    )

    def fail(*args: object) -> None:
        raise RuntimeError("audit rejected")

    event.listen(StaffEvent, "before_insert", fail)
    try:
        assert client.post(path, headers=admin, json=cmd).status_code == 500
    finally:
        event.remove(StaffEvent, "before_insert", fail)
    assert client.get("me", headers=staff["learner"]).status_code == 200
    decision = client.post(path, headers=admin, json=cmd)
    assert decision.status_code == 200
    assert client.get("me", headers=staff["learner"]).status_code == 401
    assert client.post(path, headers=admin, json=cmd).status_code == 412
    assert (
        client.post(path, headers=admin, json=dict(cmd, version=2, action="reactivate")).status_code
        == 200
    )
    assert client.get("me", headers=staff["learner"]).status_code == 401
    today = str(datetime.now(UTC).date())
    params = dict(
        start=today,
        end=today,
        actor_id=own["user_id"],
        resource=uid,
        action="suspend",
        outcome="suspended",
        request_id=decision.headers["X-Request-ID"],
    )
    audit = client.get("admin/events", params=params, headers=staff["auditor"]).json()
    assert len(audit["items"]) == 1
    assert (
        client.get("admin/events", params=params | dict(offset=1), headers=staff["auditor"]).json()[
            "items"
        ]
        == []
    )
    assert client.get("admin/events", params=params, headers=admin).status_code == 403
    body = dict(reason="access_review", filters=dict(start=today, end=today, resource=uid))
    assert client.post("admin/events/export", headers=admin, json=body).status_code == 403
    result = client.post("admin/events/export", headers=staff["auditor"], json=body).json()
    assert result["rows"] == 2 and "password" not in result["csv"]
    assert (
        client.post(
            "admin/analytics/export", headers=admin, json=dict(reason="compliance_review", days=30)
        ).status_code
        == 200
    )
    assert client.get(
        "admin/events",
        headers=staff["auditor"],
        params=dict(start=today, end=today, action="export"),
    ).json()["items"]
    assert (
        client.get(
            "admin/events", params=dict(start="2000-01-01", end=today), headers=staff["auditor"]
        ).status_code
        == 422
    )


def test_safety(client: TestClient, admin: dict[str, str], staff: Roles) -> None:
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work
    uid = client.get("me", headers=staff["learner"]).json()["id"]
    path = "admin/users/" + uid
    sid = client.get(path, headers=admin).json()["sessions"][0]["id"]
    cmd = dict(reason="access_review", action="revoke", version=1, session=sid)
    assert client.post(path, headers=admin, json=cmd).status_code == 200
    assert client.get("me", headers=staff["learner"]).status_code == 401
    actor = client.get("admin/me", headers=admin).json()
    editor = client.get("admin/me", headers=staff["editor"]).json()["user_id"]

    async def prepare() -> None:
        async with work() as tx:
            await tx.session.execute(
                update(Credential)
                .where(Credential.user_id == UUID(editor))
                .values(factor=b"fixture")
            )
            await tx.commit()

    client.portal.call(prepare)
    assert (
        client.post(
            "admin/users/" + editor,
            headers=admin,
            json=dict(action="role", role="reviewer", version=1, reason="staff_reassignment"),
        ).status_code
        == 200
    )
    assert client.get("admin/me", headers=staff["editor"]).status_code == 401

    async def inspect() -> None:
        for query in (
            "UPDATE administration_event SET reason='changed'",
            "DELETE FROM administration_event",
        ):
            with pytest.raises(DBAPIError, match="immutable publication"):
                async with work() as tx:
                    await tx.session.execute(text(query))
        async with work() as tx:
            await tx.session.execute(
                update(Session)
                .where(Session.id == UUID(actor["session_id"]))
                .values(created=datetime.now(UTC) - timedelta(minutes=11))
            )
            await tx.commit()

    client.portal.call(inspect)
    assert client.post(path, headers=admin, json=cmd).json()["code"] == "fresh_login_required"
    assert "'=SUM" in csv_text([dict(value="=SUM(A1)")], ["value"])


async def populate(db: Any, now: datetime, size: int) -> None:
    ids = [uuid4() for _ in range(size)]
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    await db.execute(
        insert(Account),
        [
            dict(id=u, status="active", locale="en", registered_at=midnight - timedelta(days=8))
            for u in ids
        ],
    )
    await db.execute(
        insert(Credential),
        [
            dict(
                user_id=u,
                role="learner",
                email=f"{u}@example.org",
                password_hash="disabled",
                verified_at=now,
            )
            for u in ids
        ],
    )
    await db.execute(
        insert(Evidence),
        [
            dict(
                id=uuid4(),
                learner=u,
                revision=uuid4(),
                concepts=[{"key": "fixture", "revision": 1}],
                evidence="lesson",
                occurred_at=midnight - timedelta(days=1) if i % 2 == 0 else midnight,
            )
            for i, u in enumerate(ids)
        ],
    )
    await db.execute(
        insert(PracticeSession),
        [
            dict(
                id=uuid4(),
                learner=u,
                locale="fr",
                size=1,
                started=midnight,
                completed=midnight if i % 2 else None,
            )
            for i, u in enumerate(ids)
        ],
    )
    await db.execute(
        insert(ExamRow),
        [
            dict(
                id=uuid4(),
                learner=u,
                key=uuid4(),
                locale="en",
                spec={},
                started=midnight,
                deadline=now,
                version=2,
                state="COMPLETED",
                answers={},
                result={"passed": i % 2 == 0},
                finalized=midnight,
            )
            for i, u in enumerate(ids)
        ],
    )


def test_metrics(client: TestClient) -> None:
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work

    async def run() -> None:
        async with work() as tx:
            now = datetime(2042, 6, 1, 12, tzinfo=UTC)
            c = catalog(tx, testing=True)
            empty = await dashboard(c, 7, now)
            assert empty["metrics"]["mock_pass_pct"] is None
            assert empty["metrics"]["daily_active"] == 0
            assert cohort(4, 4) == "suppressed"
            await populate(tx.session, now, 10)
            result = await dashboard(c, 30, now)
            m = result["metrics"]
            assert m["day_7_retention_pct"] == 50 and m["day_7_cohort"] == 10
            assert m["daily_active"] == 5 and m["monthly_active"] == 10
            assert m["lesson_completions"] == 10 and m["practice_completion_pct"] == 50
            assert m["mock_completion_pct"] == 100 and m["mock_pass_pct"] == 50
            assert len(result["trend"]) == 30 and result["trend"][-9]["registrations"] == 10

    client.portal.call(run)


def test_inventory(client: TestClient, staff: Roles, admin: dict[str, str], sample: Data) -> None:
    def inventory() -> Data:
        data: Data = client.get("admin/analytics", headers=admin).json()["inventory"]
        return data

    before = inventory()
    rows = confirmed_import(client, staff["editor"], sample).json()["items"]
    assert inventory() == before
    for row in rows:
        for version, action in enumerate(("submit", "approve", "publish"), 1):
            assert (
                client.post(
                    f"admin/content/{row['id']}/actions",
                    headers=staff["editor" if version == 1 else "reviewer"],
                    json=dict(
                        action=action, version=version, bilingual=version == 2, reason="checked"
                    ),
                ).status_code
                == 200
            )
    after = inventory()
    for key in ("practice_questions", "mock_questions"):
        assert after[key] == before[key] + 1
    assert (
        client.post(
            f"admin/content/{rows[7]['id']}/actions",
            headers=staff["reviewer"],
            json=dict(
                action="withdraw",
                version=4,
                reason="checked",
                comment="Withdraw test practice item",
            ),
        ).status_code
        == 200
    )
    remaining = inventory()
    assert remaining["practice_questions"] == before["practice_questions"]
    assert remaining["mock_questions"] == after["mock_questions"]


def test_erased_account(
    client: TestClient, config: Settings, staff: Roles, admin: dict[str, str]
) -> None:
    from citizenpath.modules.users.persistence import Users
    from citizenpath.workers.run import erase_one

    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work
    uid = client.get("me", headers=staff["learner"]).json()["id"]
    path = "admin/users/" + uid
    sid = client.get(path, headers=admin).json()["sessions"][0]["id"]
    assert (
        client.post(
            path,
            headers=admin,
            json=dict(action="revoke", session=sid, version=1, reason="access_review"),
        ).status_code
        == 200
    )

    async def close() -> None:
        async with work() as tx:
            await Users(tx.session).transition(UUID(uid), "closing")
            await tx.commit()

    async def erase() -> None:
        async with work() as tx:
            assert await erase_one(tx, Crypto(config))

    client.portal.call(close)
    assert client.get(path, headers=admin).json()["closing_at"]
    client.portal.call(erase)
    assert client.get(path, headers=admin).status_code == 404
    today = str(datetime.now(UTC).date())
    events = client.get(
        "admin/events", headers=staff["auditor"], params=dict(start=today, end=today, resource=uid)
    ).json()["items"]
    assert len(events) == 1 and events[0]["outcome"] == "revoked"


def test_live_lesson_counts(
    client: TestClient, config: Settings, staff: Roles, admin: dict[str, str]
) -> None:
    from test_content import seed_sessions
    from test_mobile_inventory import publish

    items = publish(client, config, staff, study=True)["items"]
    lesson = next(item for item in items if item["kind"] == "lesson")
    revision = client.get("lessons/" + lesson["key"]).json()["revision_id"]

    def count() -> int:
        value = client.get("admin/analytics", headers=admin).json()["metrics"]["lesson_completions"]
        assert isinstance(value, int)
        return value

    learners = [seed_sessions(client, config, ("learner",))["learner"] for _ in range(6)]
    path = "me/completions/" + revision
    for h in learners[:5]:
        assert client.put(path, headers=h).status_code == 204
    baseline = count()
    for _ in range(2):
        assert client.put(path, headers=learners[-1]).status_code == 204
    assert count() == baseline + 1
