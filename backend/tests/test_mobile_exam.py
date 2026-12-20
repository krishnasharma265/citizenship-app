"""Generate a separate synthetic mock pool only inside the disposable test database."""

from copy import deepcopy
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from test_content import confirmed_import
from test_content import staff as staff
from test_mobile_inventory import cards, text

from citizenpath.modules.examinations.service import CURRENT
from citizenpath.settings import Settings


def mock_bundle() -> dict[str, Any]:
    # Keep only fresh, namespaced bibliographic and hierarchy records.
    base = cards()["items"]
    items = [row for row in base if row["kind"] != "question"]
    templates = {row["format"]: row for row in base if row["kind"] == "question"}
    topics = [r for r in items if r["kind"] == "concept"]
    for number in range(CURRENT.count):
        kind = CURRENT.formats[number % len(CURRENT.formats)]
        question = deepcopy(templates[kind])
        concept = topics[(number // 2) % len(topics)]
        city = "Toronto" if "ontario" in concept["key"] else "Winnipeg"
        other = "Winnipeg" if city == "Toronto" else "Toronto"
        label = number + 1
        question.update(
            key=concept["key"] + f"-mock-{label}",
            pool="mock",
            concepts=[dict(key=concept["key"], revision=1)],
            explanation=text(
                f"Test card {label} lists {city}.", f"La fiche de test {label} indique {city}."
            ),
        )
        if kind == "true_false":
            match = number % 3 != 0
            option = city if match else other
            question.update(
                correct="true" if match else "false",
                prompt=text(
                    f"Test card {label}: {city}. Does this card list {option}?",
                    f"Fiche de test {label} : {city}. Cette fiche indique-t-elle {option}?",
                ),
            )
        else:
            question.update(
                correct=city.lower(),
                prompt=text(
                    f"Test card {label}: {city}. Which city is shown?",
                    f"Fiche de test {label} : {city}. Quelle ville est indiquée?",
                ),
            )
        items.append(question)
    return dict(schema_version=1, items=items)


def publish_mock(
    client: TestClient, config: Settings, staff: dict[str, dict[str, str]]
) -> list[str]:
    if config.environment != "testing" or not config.database_url.get_secret_value().endswith(
        "@127.0.0.1:55433/cp_test"
    ):
        raise RuntimeError("Isolated test database required")
    bundle = mock_bundle()
    response = confirmed_import(client, staff["editor"], bundle)
    assert response.status_code == 200
    keys = []
    for item, row in zip(bundle["items"], response.json()["items"], strict=True):
        if item["kind"] == "question":
            keys.append(row["id"])
        for role, action, version in (
            ("editor", "submit", 1),
            ("reviewer", "approve", 2),
            ("reviewer", "publish", 3),
        ):
            result = client.post(
                f"admin/content/{row['id']}/actions",
                headers=staff[role],
                json=dict(
                    action=action,
                    bilingual=action == "approve",
                    version=version,
                    reason="isolated_mock_review",
                ),
            )
            assert result.status_code == 200
    return keys


def test_mobile_exam(
    client: TestClient, config: Settings, staff: dict[str, dict[str, str]]
) -> None:
    ids = publish_mock(client, config, staff)
    h = staff["learner"]
    assert client.get("attempts").status_code == 401
    home = client.get("attempts", headers=h).json()
    assert home["specification"]["count"] == CURRENT.count
    assert home["specification"]["threshold"] == CURRENT.threshold
    assert home["items"] == []
    post = h | {"Idempotency-Key": str(uuid4())}
    data = client.post("attempts", headers=post, json={"locale": "fr"}).json()
    path = "attempts/" + data["id"]
    assert {q["id"] for q in data["questions"]} == set(ids)
    assert {q["format"] for q in data["questions"]} == set(CURRENT.formats)
    assert client.get("attempts", headers=staff["editor"]).json()["items"] == []
    row = client.get("attempts", headers=h).json()["items"][0]
    assert row["id"] == data["id"] and row["state"] == "IN_PROGRESS"
    assert not {"answers", "questions", "review", "key"} & row.keys()
    early = client.post(path + "/submit?timeout_only=true", headers=h).json()
    assert early["state"] == "IN_PROGRESS" and "review" not in early
    q = data["questions"][0]
    v1 = h | {"If-Match": '"1"'}
    assert (
        client.put(
            path + "/answers/1",
            headers=v1,
            json=dict(revision=q["id"], choice=q["options"][0]["id"]),
        ).status_code
        == 200
    )
    assert client.post(path + "/submit", headers=v1).status_code == 412
    v2 = h | {"If-Match": '"2"'}
    final = client.post(path + "/submit", headers=v2).json()
    assert final["state"] == "COMPLETED" and len(final["review"]) == CURRENT.count
    assert client.post(path + "/submit", headers=v2).json()["result"] == final["result"]
    summary = client.get("attempts", headers=h).json()["items"][0]
    assert summary["percentage"] == final["result"]["percentage"]
    assert summary["passed"] == final["result"]["passed"]

    for identity in ids:
        assert (
            client.post(
                f"admin/content/{identity}/actions",
                headers=staff["reviewer"],
                json=dict(
                    action="withdraw",
                    comment="Remove unsafe fixture",
                    version=4,
                    reason="fixture_cleanup",
                ),
            ).status_code
            == 200
        )
    suppressed = client.get(path, headers=h).json()
    assert suppressed["result"] == final["result"] and "review" not in suppressed
