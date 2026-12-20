from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4, uuid5

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from test_content import confirmed_import
from test_content import sample as sample
from test_content import staff as staff

from citizenpath.modules.administration import persistence
from citizenpath.modules.progress.models import Evidence, Observations
from citizenpath.modules.progress.public import Observation
from citizenpath.modules.questions.grading import grade
from citizenpath.modules.questions.models import PracticeSession, Turn
from citizenpath.modules.questions.practice import prune_guests
from citizenpath.modules.questions.public import Question

type Headers = dict[str, str]
type Data = dict[str, Any]
START = "practice/sessions"
ANSWER = "practice/answers"


@pytest.mark.parametrize("index", [7, 8])
def test_grading(index: int, sample: Data) -> None:
    question = Question.model_validate(sample["items"][index])
    revision = uuid4()
    for i, opt in enumerate(question.options):
        result = grade(question, revision, uuid5(revision, str(i)), "fr")
        assert result["correct"] == (opt.key == question.correct)
        assert result["explanation"] == question.explanation.fr
    with pytest.raises(ValueError):
        grade(question, revision, uuid4(), "en")


@pytest.fixture
def bank(client: TestClient, staff: dict[str, Headers], sample: Data) -> list[str]:
    items = sample["items"]
    extra = deepcopy(items[8])
    extra.update(
        pool="practice",
        key=extra["key"] + "-extra",
        difficulty="advanced",
        concepts=items[7]["concepts"],
    )
    items.append(extra)
    result = confirmed_import(client, staff["editor"], sample)
    assert result.status_code == 200, result.text
    ids = [item["id"] for item in result.json()["items"]]
    for rid in ids:
        for action, version, role in (
            ("submit", 1, "editor"),
            ("approve", 2, "reviewer"),
            ("publish", 3, "reviewer"),
        ):
            assert (
                client.post(
                    f"admin/content/{rid}/actions",
                    headers=staff[role],
                    json=dict(
                        action=action,
                        bilingual=action == "approve",
                        version=version,
                        reason="checked",
                    ),
                ).status_code
                == 200
            )
    return ids


def filters(sample: Data) -> Data:
    items = sample["items"]
    return dict(
        locale="fr",
        length=1,
        chapter=items[2]["key"],
        topic=items[3]["key"],
        concept=items[5]["key"],
        difficulty="introductory",
    )


def answer(session: Data) -> Data:
    q = session["question"]
    return dict(session_id=session["id"], revision=q["id"], choice=q["options"][0]["id"])


def test_guest(client: TestClient, bank: list[str], sample: Data) -> None:
    f = filters(sample)
    for invalid in (
        dict(length=2),
        dict(difficulty="intermediate"),
        dict(topic="none"),
        dict(chapter="none"),
        dict(concept=sample["items"][4]["key"]),
    ):
        assert client.post(START, json=f | invalid).json()["code"] == "insufficient_questions"
    for invalid in (dict(locale="de"), dict(length=0), dict(length=51), dict(pool="mock")):
        assert client.post(START, json=f | invalid).status_code == 422
    response = client.post(START, json=f)
    assert response.status_code == 201, response.text
    data = response.json()
    token = data.pop("guest_token")
    path = START + "/" + data["id"]
    headers = {"X-Practice-Token": token, "Idempotency-Key": str(uuid4())}
    assert client.get(path).status_code == 404
    assert client.get(path, headers=headers).json() == data
    assert data["question"]["id"] == bank[7]
    assert data["question"]["prompt"] == sample["items"][7]["prompt"]["fr"]
    assert set(data["question"]) == {"prompt", "format", "options", "id"}
    body = answer(data)
    body["choice"] = str(uuid5(UUID(bank[7]), "0"))
    assert (
        client.post(ANSWER, json=body, headers={"Idempotency-Key": str(uuid4())}).status_code == 404
    )
    result = client.post(ANSWER, json=body, headers=headers).json()
    assert result["completed"] and not result["correct"]
    assert result["correct_answer"]["label"] == "Toronto"
    assert result["explanation"] == sample["items"][7]["explanation"]["fr"]
    assert result["sources"][0]["url"] == sample["items"][0]["url"]
    assert client.post(ANSWER, json=body, headers=headers).json() == result
    assert client.get("me/practice", headers=headers).status_code == 401
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work

    async def check() -> None:
        async with work() as tx:
            turn = await tx.session.get(Turn, (UUID(data["id"]), UUID(bank[7])))
            assert turn.correct is None and turn.submission
            assert await tx.session.get(Evidence, turn.submission) is None

    client.portal.call(check)


def test_authenticated(
    client: TestClient,
    bank: list[str],
    sample: Data,
    staff: dict[str, Headers],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    learner = staff["learner"]
    f = filters(sample)
    data = client.post(START, json=f, headers=learner).json()
    path = START + "/" + data["id"]
    assert client.get(path, headers=staff["editor"]).status_code == 404
    assert client.get(path).status_code == 404
    assert client.get(path, headers=learner).json() == data
    headers = learner | {"Idempotency-Key": str(uuid4())}
    body = answer(data)
    body["choice"] = str(uuid5(UUID(bank[7]), "1"))
    assert (
        client.post(ANSWER, json=body | {"revision": bank[8]}, headers=headers).status_code == 409
    )
    assert (
        client.post(ANSWER, json=body | {"choice": str(uuid4())}, headers=headers).status_code
        == 422
    )
    real = Observations.record

    async def fail(self: Observations, event: Observation) -> None:
        await real(self, event)
        raise RuntimeError("simulated recorder failure")

    with monkeypatch.context() as m:
        m.setattr(Observations, "record", fail)
        failure = client.post(ANSWER, json=body, headers=headers)
        assert failure.status_code == 500 and "simulated" not in failure.text
    assert client.get(path, headers=learner).json() == data

    def submit(_: int) -> Data:
        response = client.post(ANSWER, json=body, headers=headers)
        assert response.status_code == 200, response.text
        return dict(response.json())

    with ThreadPoolExecutor(2) as pool:
        a, b = pool.map(submit, range(2))
    assert a == b and a["correct"] and a["completed"]
    assert (
        client.post(ANSWER, json=body | {"choice": str(uuid4())}, headers=headers).status_code
        == 409
    )
    assert client.get(path, headers=learner).json()["completed"]
    assert client.get("me/practice", headers=staff["editor"]).json() == []
    history = client.get("me/practice", headers=learner).json()
    assert len(history) == 1 and history[0]["results"][0]["correct"]
    assert "explanation" not in str(history)
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work

    async def check() -> None:
        async with work() as tx:
            rows = list(
                await tx.session.scalars(select(Evidence).where(Evidence.revision == UUID(bank[7])))
            )
            assert len(rows) == 1 and rows[0].correct and rows[0].evidence == "practice"
            assert rows[0].concepts == sample["items"][7]["concepts"]

    client.portal.call(check)
    with monkeypatch.context() as m:
        m.setattr(persistence, "today_utc", lambda: datetime.now(UTC).date() + timedelta(days=2))
        assert client.post(ANSWER, json=body, headers=headers).status_code == 410
    other = client.post(START, json=f, headers=learner).json()
    assert (
        client.post(
            f"admin/content/{bank[0]}/actions",
            headers=staff["reviewer"],
            json=dict(
                action="withdraw", comment="Remove unsafe fixture", version=4, reason="checked"
            ),
        ).status_code
        == 200
    )
    assert client.get(START + "/" + other["id"], headers=learner).status_code == 410
    assert (
        client.post(
            ANSWER, json=answer(other), headers=learner | {"Idempotency-Key": str(uuid4())}
        ).status_code
        == 410
    )
    assert client.post(ANSWER, json=body, headers=headers).status_code == 410


def test_sequence(
    client: TestClient, bank: list[str], sample: Data, staff: dict[str, Headers]
) -> None:
    learner = staff["learner"]
    f = filters(sample) | dict(locale="en", length=2, difficulty=None)
    first = client.post(START, json=f, headers=learner).json()
    sid = first["id"]
    path = START + "/" + sid
    ids = {bank[7], bank[10]}
    ids.remove(first["question"]["id"])
    future = ids.pop()
    headers = learner | {"Idempotency-Key": str(uuid4())}
    body = answer(first)
    assert client.post(ANSWER, json=body | {"revision": future}, headers=headers).status_code == 409
    assert (
        client.post(
            ANSWER, json=body, headers=staff["editor"] | {"Idempotency-Key": str(uuid4())}
        ).status_code
        == 404
    )
    result = client.post(ANSWER, json=body, headers=headers).json()
    assert not result["completed"]
    second = client.get(path, headers=learner).json()
    assert second["position"] == 2 and second["question"]["id"] == future
    assert client.post(ANSWER, json=answer(second), headers=headers).status_code == 409
    assert client.post(ANSWER, json=body, headers=headers).json() == result

    def submit(_: int) -> int:
        return int(
            client.post(
                ANSWER, json=answer(second), headers=learner | {"Idempotency-Key": str(uuid4())}
            ).status_code
        )

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(submit, range(2))) == [200, 409]
    assert "question" not in client.get(path, headers=learner).json()
    assert len(client.get("me/practice", headers=learner).json()[0]["results"]) == 2


def test_guest_expiry(client: TestClient, bank: list[str], sample: Data) -> None:
    session = client.post(START, json=filters(sample)).json()
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work
    sid = UUID(session["id"])

    async def age() -> None:
        async with work() as tx:
            row = await tx.session.get(PracticeSession, sid)
            row.started -= timedelta(hours=3)
            await tx.commit()

    async def cleanup() -> None:
        async with work() as tx:
            await prune_guests(tx.session)
            assert await tx.session.get(Turn, (sid, UUID(bank[7]))) is None
            await tx.commit()

    client.portal.call(age)
    headers = {"X-Practice-Token": session["guest_token"], "Idempotency-Key": str(uuid4())}
    assert client.get(START + "/" + str(sid), headers=headers).status_code == 404
    assert client.post(ANSWER, json=answer(session), headers=headers).status_code == 404
    client.portal.call(cleanup)


def test_random_selection_query() -> None:
    import asyncio
    from unittest.mock import AsyncMock

    from citizenpath.modules.questions.public import Selection

    db = AsyncMock()
    db.scalars.return_value = []
    asyncio.run(persistence.Catalog(db, {}).candidates(Selection(locale="en", length=5)))
    sql = str(db.scalars.call_args.args[0])
    assert "DISTINCT" in sql and "ORDER BY random()" in sql and "LIMIT" in sql
