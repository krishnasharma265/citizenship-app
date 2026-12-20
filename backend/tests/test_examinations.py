from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4, uuid5

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.exc import DBAPIError
from test_content import sample as sample
from test_content import staff as staff

from citizenpath.bootstrap import catalog, finalize_due
from citizenpath.modules.administration import persistence
from citizenpath.modules.administration.public import Bundle, Decision
from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.examinations import service
from citizenpath.modules.examinations.models import Attempts, ExamRow
from citizenpath.modules.examinations.service import CURRENT, Attempt, Refused
from citizenpath.modules.progress.models import Evidence, Observations
from citizenpath.modules.progress.public import Observation
from citizenpath.modules.users.public import Profile

type Data = dict[str, Any]
type Headers = dict[str, str]
type Roles = dict[str, Headers]


def actor(role: str) -> Actor:
    return Actor(Profile(uuid4(), "en", None, "active", 1), uuid4(), role)


async def publish(work: Any, items: list[Data]) -> list[UUID]:
    editor, reviewer = actor("editor"), actor("reviewer")
    async with work() as tx:
        bank = catalog(tx)
        bundle = Bundle.model_validate(dict(schema_version=1, items=items))
        ids = [UUID(str(r["id"])) for r in await bank.ingest(editor, bundle)]
        for rid in ids:
            await bank.decide(editor, rid, Decision(action="submit", version=1, reason="checked"))
            await bank.decide(
                reviewer,
                rid,
                Decision(action="approve", bilingual=True, version=2, reason="checked"),
            )
            await bank.decide(
                reviewer, rid, Decision(action="publish", version=3, reason="checked")
            )
        await tx.commit()
        return ids


@pytest.fixture
def pool(client: TestClient, sample: Data) -> Iterator[dict[str, Data]]:
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work
    items = sample["items"]
    template = items[8]
    for i in range(20):
        items.append(
            dict(
                template,
                key=template["key"] + f"-{i}",
                prompt={"en": f"Test {i}", "fr": f"Essai {i}"},
            )
        )
    ids = client.portal.call(publish, work, items)
    yield {str(rid): d for rid, d in zip(ids, items, strict=True)}

    async def withdraw() -> None:
        async with work() as tx:
            await catalog(tx).decide(
                actor("reviewer"),
                ids[0],
                Decision(
                    action="withdraw", comment="Remove unsafe fixture", version=4, reason="cleanup"
                ),
            )
            await tx.commit()

    client.portal.call(withdraw)


def start(client: TestClient, h: Headers, locale: str = "fr") -> Data:
    r = client.post("attempts", json={"locale": locale}, headers=h)
    assert r.status_code == 201, r.text
    return dict(r.json())


def headers(staff: Roles) -> Headers:
    return staff["learner"] | {"Idempotency-Key": str(uuid4())}


def answer(q: Data, correct: bool = True) -> Data:
    return dict(revision=q["id"], choice=str(uuid5(UUID(q["id"]), "0" if correct else "1")))


def test_spec_and_exact_deadline() -> None:
    now = datetime.now(UTC)
    a = Attempt(uuid4(), uuid4(), uuid4(), "en", CURRENT, now - timedelta(seconds=2700), now, ())
    with pytest.raises(Refused, match="attempt_closed"):
        a.save(now, 1, uuid4(), uuid4(), '"1"')
    assert not CURRENT.model_copy(update={"status": "draft"}).available(now.date(), "en")
    assert not CURRENT.model_copy(update={"effective_until": now.date()}).available(
        now.date(), "en"
    )


def test_shortage(client: TestClient, staff: Roles, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        persistence, "today_utc", lambda: datetime.now(UTC).date() + timedelta(days=90)
    )
    r = client.post("attempts", json={"locale": "en"}, headers=headers(staff))
    assert r.status_code == 503 and r.json()["code"] == "insufficient_inventory"


@pytest.mark.parametrize("score", [14, 15])
def test_exam(client: TestClient, staff: Roles, pool: dict[str, Data], score: int) -> None:
    h = headers(staff)

    def create(_: int) -> tuple[int, Data]:
        r = client.post("attempts", headers=h, json={"locale": "fr"})
        return r.status_code, dict(r.json())

    with ThreadPoolExecutor(2) as threads:
        one, two = threads.map(create, range(2))
    assert sorted([one[0], two[0]]) == [200, 201] and one[1]["id"] == two[1]["id"]
    data = one[1]
    path = "attempts/" + data["id"]
    assert client.get(path).status_code == 401
    assert client.get(path, headers=staff["editor"]).status_code == 404
    assert client.post(path + "/submit", headers=staff["editor"]).status_code == 404
    assert client.post("attempts", headers=h, json={"locale": "en"}).status_code == 409
    repeat = client.post("attempts", headers=h, json={"locale": "fr"}).json()
    questions = data["questions"]
    assert repeat["id"] == data["id"] and repeat["questions"] == questions
    assert len(questions) == len({q["id"] for q in questions}) == 20
    assert all(
        q["format"] == "true_false" and {o["label"] for o in q["options"]} == {"Vrai", "Faux"}
        for q in questions
    )
    assert "correct" not in str(data) and "explanation" not in str(data)
    assert all(pool[q["id"]]["pool"] == "mock" for q in questions if q["id"] in pool)
    first = path + "/answers/1"
    match = h | {"If-Match": '"1"'}
    assert client.put(first, json=answer(questions[1]), headers=match).status_code == 422
    assert (
        client.put(
            first, json=answer(questions[0]) | {"choice": str(uuid4())}, headers=match
        ).status_code
        == 422
    )

    def save(_: int) -> int:
        return int(client.put(first, json=answer(questions[0], False), headers=match).status_code)

    with ThreadPoolExecutor(2) as threads:
        assert sorted(threads.map(save, range(2))) == [200, 412]
    assert (
        client.get(path, headers=h).json()["questions"][0]["choice"]
        == answer(questions[0], False)["choice"]
    )
    for n, q in enumerate(questions[:score], 1):
        saved = client.put(
            path + f"/answers/{n}", json=answer(q), headers=h | {"If-Match": f'"{n + 1}"'}
        )
        assert saved.status_code == 200

    def finish(_: int) -> Data:
        response = client.post(path + "/submit", headers=h)
        assert response.status_code == 200, response.text
        return dict(response.json())

    with ThreadPoolExecutor(2) as threads:
        a, b = threads.map(finish, range(2))
    assert a["state"] == "COMPLETED" and a["result"] == b["result"]
    result = a["result"]
    assert result["score"] == score and result["passed"] == (score == 15)
    assert result["unanswered"] == result["incorrect"] == 20 - score
    assert result["reason"] == "manual" and result["percentage"] == score * 5
    dashboard = client.get("me/progress", headers=h).json()
    assert dashboard["mock"]["count"] == 20 and dashboard["practice"]["count"] == 0
    assert dashboard["examinations"]["completed"] == 1
    assert dashboard["examinations"]["passed"] == int(score == 15)
    assert client.get("me/missed", headers=h).json()["items"] == []
    assert a["review"][-1]["sources"] and a["review"][0]["explanation"]
    assert client.put(first, json=answer(questions[0]), headers=match).status_code == 409
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work

    async def inspect() -> None:
        async with work() as tx:
            row = await tx.session.get(ExamRow, UUID(data["id"]))
            events = list(
                await tx.session.scalars(select(Evidence).where(Evidence.learner == row.learner))
            )
            assert len(events) == 20 and all(e.evidence == "mock" for e in events)
            assert sum(e.correct for e in events) == score
        with pytest.raises(DBAPIError, match="immutable exam"):
            async with work() as tx:
                await tx.session.execute(
                    update(ExamRow).where(ExamRow.id == UUID(data["id"])).values(result={})
                )

    client.portal.call(inspect)


def test_timeout_recovery(
    client: TestClient, staff: Roles, pool: dict[str, Data], monkeypatch: pytest.MonkeyPatch
) -> None:
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work
    h = headers(staff)
    real_write = Attempts.write

    async def past(self: Attempts, a: Attempt, new: bool = False) -> None:
        # Simulate a disconnected client. Persist a genuine, already due deadline.
        a.started -= timedelta(hours=1)
        a.deadline -= timedelta(hours=1)
        a.answers[a.items[0].revision] = uuid5(a.items[0].revision, "0")
        await real_write(self, a, new)

    with monkeypatch.context() as m:
        m.setattr(Attempts, "write", past)
        data = start(client, h, "en")
    path = "attempts/" + data["id"]
    assert data["awaiting_finalization"]
    assert (
        client.put(
            path + "/answers/1",
            json=dict(revision=str(uuid4()), choice=str(uuid4())),
            headers=h | {"If-Match": '"1"'},
        ).status_code
        == 409
    )

    async def run() -> bool:
        async with work() as tx:
            return await finalize_due(tx)

    real = Observations.record_many

    async def fail(self: Observations, event: tuple[Observation, ...]) -> None:
        await real(self, event)
        raise RuntimeError("recorder failure")

    with monkeypatch.context() as m:
        m.setattr(Observations, "record_many", fail)
        with pytest.raises(RuntimeError, match="recorder failure"):
            client.portal.call(run)
    assert client.get(path, headers=h).json()["state"] == "IN_PROGRESS"
    assert client.portal.call(run)
    result = client.get(path, headers=h).json()["result"]
    assert result["reason"] == "timeout" and result["seconds_taken"] == 2700
    assert result["score"] == 1 and result["unanswered"] == 19
    assert client.post(path + "/submit", headers=h).json()["result"] == result


def test_pin_safety(
    client: TestClient, staff: Roles, pool: dict[str, Data], monkeypatch: pytest.MonkeyPatch
) -> None:
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work
    h = headers(staff)
    data = start(client, h, "en")
    path = "attempts/" + data["id"]
    q = next(q for q in data["questions"] if q["id"] in pool)
    replacement = pool[q["id"]] | {"revision": 2}
    client.portal.call(publish, work, [replacement])
    monkeypatch.setattr(
        service, "CURRENT", CURRENT.model_copy(update={"revision": 2, "duration_seconds": 2400})
    )
    resumed = client.get(path, headers=h).json()
    assert resumed["questions"] == data["questions"]
    assert resumed["specification"] == 1
    finalized = client.post(path + "/submit", headers=h).json()
    assert finalized["state"] == "COMPLETED" and len(finalized["review"]) == 20
    other = start(client, headers(staff), "en")
    assert other["specification"] == 2
    assert other["questions"] != data["questions"]
    invalid = start(client, headers(staff), "en")
    with monkeypatch.context() as m:
        m.setattr(persistence, "today_utc", lambda: datetime.now(UTC).date() + timedelta(days=90))
        expired = client.post("attempts/" + other["id"] + "/submit", headers=h).json()
        assert expired["state"] == "INVALIDATED" and "result" not in expired
    # Withdraw a pinned question rather than the fixture's cleanup source.
    shared = next(
        p["id"]
        for p in invalid["questions"]
        if p["id"] in pool
        and p["id"] in {x["id"] for x in data["questions"]}
        and p["id"] != q["id"]
    )
    assert (
        client.post(
            f"admin/content/{shared}/actions",
            headers=staff["reviewer"],
            json=dict(
                action="withdraw", comment="Remove unsafe fixture", version=4, reason="unsafe"
            ),
        ).status_code
        == 200
    )
    closed = client.post("attempts/" + invalid["id"] + "/submit", headers=h).json()
    assert closed["state"] == "INVALIDATED" and "result" not in closed
    history = client.get(path, headers=h).json()
    assert history["result"] == finalized["result"] and "review" not in history
