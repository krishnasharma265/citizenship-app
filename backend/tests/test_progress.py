import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import uuid4, uuid5
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.exc import DBAPIError
from test_content import sample as sample
from test_content import staff as staff
from test_examinations import publish

from citizenpath.content import Ref
from citizenpath.modules.authentication.crypto import Crypto
from citizenpath.modules.progress.analytics import Policy, Report, Window, performance
from citizenpath.modules.progress.models import Evidence, Observations
from citizenpath.modules.progress.public import Curriculum, Observation, Outcome
from citizenpath.modules.users.persistence import Users
from citizenpath.settings import Settings
from citizenpath.workers.run import erase_one

P = Policy(6, 60, 80, 15)
A = Ref(key="a", revision=1)
B = Ref(key="b", revision=1)
type Roles = dict[str, dict[str, str]]
type Data = dict[str, Any]


@pytest.mark.parametrize(
    ("values", "status"),
    [
        ([], "insufficient_evidence"),
        ([False] * 6, "low_observed_accuracy"),
        ([False] * 3 + [True] * 3, "improving"),
        ([True] * 6, "consistently_strong"),
        ([True, True, False] * 2, "mixed"),
    ],
)
def test_classification(values: list[bool], status: str) -> None:
    result = performance(values, P)
    assert result["classification"] == status
    if not values:
        assert result["accuracy"] is None
    assert performance(values, Policy(10, 55, 90, 20))["classification"] == "insufficient_evidence"


def test_local_calendar() -> None:
    zone = ZoneInfo("America/Toronto")
    day = date(2026, 3, 8)
    start, end = Window(zone, day, day).bounds()
    assert end - start == timedelta(hours=23)
    uid = uuid4()
    times = [start - timedelta(minutes=1), start, end - timedelta(minutes=1), end]
    events = [Observation(uuid4(), uid, uuid4(), (A,), True, t) for t in times]
    data = Report(events, [], Window(zone, day - timedelta(days=1), day + timedelta(days=1)), P)
    assert data.streaks() == dict(current=3, longest=3, active_days=3)
    assert [r["activity"] for r in data.calendar()] == [1, 2, 1]
    assert [r["activity"] for r in data.calendar(True)] == [1, 3]
    assert Report([], [], data.window, P).streaks()["current"] == 0


def test_readiness_and_shared_concepts() -> None:
    today = date(2026, 12, 18)
    now = datetime.now(UTC)
    tree = Curriculum(
        {"chapter"}, {"topic"}, {"a", "b"}, {A: ("topic", "chapter"), B: ("topic", "chapter")}, {}
    )
    uid = uuid4()
    events = [Observation(uuid4(), uid, uuid4(), (A, B), i < 16, now) for i in range(20)]
    report = Report(events, [], Window(ZoneInfo("UTC"), today, today), P)
    assert report.readiness(tree)["status"] == "insufficient_evidence"
    report.outcomes = [Outcome(uuid4(), 1, now, i < 2, 80 if i < 2 else 60) for i in range(3)]
    assert report.readiness(tree)["status"] == "meets_study_targets"
    report.events.append(Observation(uuid4(), uid, uuid4(), (A,), False, now))
    assert report.readiness(tree)["status"] == "needs_practice"
    for level in ("topics", "chapters", "concepts"):
        areas = report.areas(tree, level)
        assert areas[0]["practice"] == performance([i < 16 for i in range(21)], P)
    assert len(report.areas(tree, "concepts")) == 2


def test_learning(
    client: TestClient, staff: Roles, sample: Data, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert client.portal and isinstance(client.app, FastAPI)
    work = client.app.state.unit_of_work
    items = sample["items"]
    ids = client.portal.call(publish, work, items)
    h = staff["learner"]
    progress = "me/progress"
    assert client.get(progress).status_code == 401
    assert client.get(progress + "?learner=other", headers=h).status_code == 422
    assert client.get(progress + "?timezone=Not/AZone", headers=h).status_code == 422
    assert client.get(progress + "?start=2024-01-01&end=2026-01-01", headers=h).status_code == 422
    assert client.get(progress, headers=h).json()["practice"]["accuracy"] is None
    lesson = client.get("lessons/" + items[6]["key"]).json()
    assert lesson["revision_id"] == str(ids[6])
    path = "me/completions/" + lesson["revision_id"]
    real = Observations.record

    async def fail(self: Observations, event: Observation) -> None:
        await real(self, event)
        raise RuntimeError("test rollback")

    with monkeypatch.context() as m:
        m.setattr(Observations, "record", fail)
        assert client.put(path, headers=h).status_code == 500
    assert client.get(progress, headers=h).json()["lesson_events"] == 0

    def complete(_: int) -> int:
        return int(client.put(path, headers=h).status_code)

    with ThreadPoolExecutor(2) as threads:
        assert list(threads.map(complete, range(2))) == [204, 204]
    session = client.post(
        "practice/sessions", headers=h, json=dict(concept=items[5]["key"], locale="fr", length=1)
    ).json()
    result = client.post(
        "practice/answers",
        headers=h | {"Idempotency-Key": str(uuid4())},
        json=dict(session_id=session["id"], revision=str(ids[7]), choice=str(uuid5(ids[7], "0"))),
    )
    assert result.status_code == 200 and not result.json()["correct"]
    row = client.get(progress, headers=h).json()
    assert row["lessons"]["completed"] == row["lesson_events"] == 1
    assert row["practice"]["count"] == 1 and row["mock"]["count"] == 0
    assert client.get(progress, headers=staff["editor"]).json()["lesson_events"] == 0
    for category, index in (("chapters", 2), ("topics", 3), ("concepts", 5)):
        rows = client.get(progress + "/" + category + "?limit=100", headers=h).json()["items"]
        area = next(r for r in rows if r["key"] == items[index]["key"])
        assert area["practice"]["accuracy"] == 0
    for metric in ("weak-areas", "activity", "trends", "streaks", "readiness", "examinations"):
        assert client.get(progress + "/" + metric + "?limit=1", headers=h).status_code == 200
    missed = client.get("me/missed?locale=fr", headers=h).json()["items"]
    assert len(missed) == 1 and missed[0]["id"] == str(ids[7]) and "correct" not in str(missed)
    assert client.get("me/missed", headers=staff["editor"]).json()["items"] == []
    replacements = client.portal.call(publish, work, [dict(items[i], revision=2) for i in (6, 7)])
    assert client.get("me/missed", headers=h).json()["items"][0]["id"] == str(replacements[1])
    assert client.put(path, headers=h).status_code == 404
    assert client.get(progress, headers=h).json()["lessons"]["completed"] == 0
    assert client.put("me/completions/" + str(replacements[0]), headers=h).status_code == 204
    assert (
        client.post(
            f"admin/content/{ids[0]}/actions",
            headers=staff["reviewer"],
            json=dict(
                action="withdraw", comment="Remove unsafe fixture", reason="unsafe", version=4
            ),
        ).status_code
        == 200
    )
    assert client.get("me/missed", headers=h).json()["items"] == []
    row = client.get(progress, headers=h).json()
    assert row["lessons"]["completed"] == 0 and row["lesson_events"] == 2
    assert row["practice"]["count"] == 1


def test_concurrent_evidence_and_erasure(
    client: TestClient, staff: Roles, config: Settings
) -> None:
    assert client.portal and isinstance(client.app, FastAPI)
    work = client.app.state.unit_of_work
    crypto = Crypto(config)
    uid, _ = crypto.read(staff["learner"]["Authorization"][7:])
    event = Observation(uuid4(), uid, uuid4(), (A,), False, datetime.now(UTC))

    async def write(e: Observation) -> None:
        async with work() as tx:
            await Observations(tx.session).record(e)
            await tx.commit()

    async def exercise() -> None:
        await asyncio.gather(write(event), write(event), write(replace(event, id=uuid4())))
        with pytest.raises(ValueError, match="Conflicting"):
            await write(replace(event, correct=True))
        with pytest.raises(DBAPIError, match="immutable learning"):
            async with work() as tx:
                await tx.session.execute(
                    update(Evidence).where(Evidence.id == event.id).values(correct=True)
                )
        async with work() as tx:
            rows = await tx.session.scalars(select(Evidence).where(Evidence.learner == uid))
            assert len(list(rows)) == 2
            await Users(tx.session).transition(uid, "closing")
            await tx.commit()
        async with work() as tx:
            assert await erase_one(tx, crypto)
        async with work() as tx:
            assert await tx.session.get(Evidence, event.id) is None

    client.portal.call(exercise)
