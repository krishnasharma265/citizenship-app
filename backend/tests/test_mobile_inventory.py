"""Short-lived, original card exercises. Never export the generated test bundle."""

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_content import DEMO, IMPORT, confirmed_import
from test_content import staff as staff

from citizenpath.bootstrap import catalog, create_app
from citizenpath.settings import Settings

type Data = dict[str, Any]


def text(en: str, fr: str) -> dict[str, str]:
    return {"en": en, "fr": fr}


def cards(*, study: bool = False) -> Data:
    today = datetime.now(UTC).date()
    prefix = f"synthetic8d-{uuid4().hex[:8]}-"

    def pin(key: str) -> Data:
        return {"key": prefix + key, "revision": 1}

    def item(kind: str, key: str, **fields: Any) -> Data:
        return dict(
            pin(key),
            kind=kind,
            verified_on=str(today),
            review_due=str(today + timedelta(days=1)),
            reuse="link_only" if kind == "source" else "original",
            rights_record="synthetic8d-test-only",
            **(
                dict(
                    evidence=dict(
                        verification_record="test", attribution="test", restrictions="isolated"
                    ),
                    **(
                        {"classification": "administrative"}
                        if kind == "source"
                        else {"category": "application"}
                    ),
                )
                if kind in ("source", "guide")
                else {}
            ),
            **fields,
        )

    # Reuse only the existing regions link and bibliographic metadata.
    reference = json.loads(DEMO.read_text())["items"][0]
    items = [
        item(
            "source",
            "regions",
            **{k: reference[k] for k in ("title", "url", "locator", "authority")},
        )
    ]
    sources = [pin("regions")]
    items.append(
        item("chapter", "cards", title=text("Test cards", "Fiches de test"), sources=sources)
    )
    for topic, city, other in [
        ("ontario", "Toronto", "Winnipeg"),
        ("manitoba", "Winnipeg", "Toronto"),
    ]:
        name = topic.title()
        items.append(
            item("topic", topic, title=text(name, name), chapter=pin("cards"), sources=sources)
        )
        concept = topic + "-pair"
        items.append(
            item(
                "concept",
                concept,
                title=text("Test pair", "Paire de test"),
                topic=pin(topic),
                sources=sources,
            )
        )
        if study:
            items.append(
                item(
                    "lesson",
                    topic + "-lesson",
                    topic=pin(topic),
                    concepts=[pin(concept)],
                    sources=sources,
                    title=text("Read the card", "Lire la fiche"),
                    body=text(
                        f"Test pair: {name} and {city}.", f"Paire de test : {name} et {city}."
                    ),
                )
            )
        for i, difficulty in enumerate(("introductory", "intermediate", "advanced")):
            binary = i == 1
            prompt = text(
                f"Test card: {name} — {city}. Is the city {other}?",
                f"Fiche de test : {name} — {city}. La ville est-elle {other}?",
            )
            options = [
                dict(key="true", label=text("True", "Vrai")),
                dict(key="false", label=text("False", "Faux")),
            ]
            if not binary:
                prompt = text(
                    f"Test card: {name} — {city}. Select the city."
                    if not i
                    else f"Which city completes the test pair {name} — …?",
                    f"Fiche de test : {name} — {city}. Sélectionnez la ville."
                    if not i
                    else f"Quelle ville complète la paire de test {name} — …?",
                )
                options = [dict(key=c.lower(), label=text(c, c)) for c in (city, other, "Halifax")]
            items.append(
                item(
                    "question",
                    f"{topic}-{i}",
                    pool="practice",
                    difficulty=difficulty,
                    concepts=[pin(concept)],
                    sources=sources,
                    prompt=prompt,
                    options=options,
                    format="true_false" if binary else "multiple_choice",
                    correct="false" if binary else city.lower(),
                    explanation=text(
                        f"The test card pairs {name} with {city}.",
                        f"La fiche de test associe {name} à {city}.",
                    ),
                )
            )
    if study:
        link = json.loads(DEMO.read_text())["items"][1]
        items.append(
            item(
                "source",
                "application",
                **{k: link[k] for k in ("title", "url", "locator", "authority")},
            )
        )
        items.append(
            item(
                "guide",
                "check",
                sources=[pin("application")],
                title=text("Test checklist", "Liste de test"),
                disclaimer=text("Test only. No advice.", "Test uniquement. Aucun conseil."),
                steps=[
                    dict(
                        instruction=text("Find the official link.", "Repérez le lien officiel."),
                        checklist=[text("Check the address.", "Vérifiez l’adresse.")],
                        handoff=link["url"],
                    )
                ],
            )
        )
    return dict(schema_version=1, items=items)


def publish(
    client: TestClient, config: Settings, staff: dict[str, dict[str, str]], *, study: bool = False
) -> Data:
    if config.environment != "testing" or not config.database_url.get_secret_value().endswith(
        "@127.0.0.1:55433/cp_test"
    ):
        raise RuntimeError("Requires isolated test database")
    bundle = cards(study=study)
    result = confirmed_import(client, staff["editor"], bundle)
    assert result.status_code == 200
    for row in result.json()["items"]:
        for role, action, version in (
            ("editor", "submit", 1),
            ("reviewer", "approve", 2),
            ("reviewer", "publish", 3),
        ):
            response = client.post(
                f"admin/content/{row['id']}/actions",
                headers=staff[role],
                json=dict(
                    action=action,
                    bilingual=action == "approve",
                    version=version,
                    reason="fixture_check",
                ),
            )
            assert response.status_code == 200
    return bundle


def test_isolated_cards(
    client: TestClient, config: Settings, staff: dict[str, dict[str, str]]
) -> None:
    bundle = publish(client, config, staff)
    chapter = bundle["items"][1]["key"]
    for locale in ("en", "fr"):
        response = client.post(
            "practice/sessions", json=dict(chapter=chapter, locale=locale, length=6)
        )
        assert response.status_code == 201
        view = response.json()
        headers = {"X-Practice-Token": view["guest_token"]}
        formats = set()
        for index in range(6):
            q = view["question"]
            formats.add(q["format"])
            assert set(q) == {"id", "prompt", "format", "options"}
            assert ("Fiche" in q["prompt"] or "Quelle" in q["prompt"]) == (locale == "fr")
            answer = client.post(
                "practice/answers",
                headers=headers | {"Idempotency-Key": str(uuid4())},
                json=dict(session_id=view["id"], revision=q["id"], choice=q["options"][0]["id"]),
            )
            assert answer.status_code == 200
            assert answer.json()["completed"] == (index == 5)
            assert answer.json()["sources"][0]["url"] == bundle["items"][0]["url"]
            view = client.get("practice/sessions/" + view["id"], headers=headers).json()
        assert formats == {"true_false", "multiple_choice"} and view["completed"]

    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work

    async def hidden() -> None:
        async with work() as tx:
            assert not await catalog(tx).browse("chapter", key=chapter)

    client.portal.call(hidden)

    # Same isolated database, non-testing configuration. No import or selection.
    normal = config.model_copy(update={"environment": "development", "mail_mode": "development"})
    with TestClient(create_app(normal), base_url=config.public_origin + "/api/v1/") as other:
        other.headers["Origin"] = config.public_origin
        other.headers["X-CSRF-Token"] = other.get("auth/context").json()["csrf_token"]
        assert (
            other.post(IMPORT + "?dry_run=true", json=cards(), headers=staff["editor"]).json()[
                "code"
            ]
            == "test_inventory_only"
        )
        assert (
            other.post(
                "practice/sessions", json=dict(chapter=chapter, locale="en", length=1)
            ).status_code
            == 409
        )


def test_study_history(
    client: TestClient, config: Settings, staff: dict[str, dict[str, str]]
) -> None:
    items = publish(client, config, staff, study=True)["items"]
    learner = staff["learner"]
    guide = items[-1]
    for locale, lesson in zip(
        ("en", "fr"), [i for i in items if i["kind"] == "lesson"], strict=True
    ):
        params = {"locale": locale}
        view = client.get("lessons/" + lesson["key"], params=params).json()
        assert view["body"] == lesson["body"][locale]
        page = client.get("guidance/" + guide["key"], params=params).json()
        assert page["title"] == guide["title"][locale]
        path = "me/completions/" + view["revision_id"]
        for _ in range(2):
            assert client.put(path, headers=learner).status_code == 204
        session = client.post(
            "practice/sessions",
            headers=learner,
            json=dict(locale=locale, length=1, topic=lesson["topic"]["key"]),
        ).json()
        q = session["question"]
        assert not {"correct", "explanation"} & q.keys()
        payload = dict(session_id=session["id"], revision=q["id"], choice=q["options"][0]["id"])
        headers = learner | {"Idempotency-Key": str(uuid4())}
        for _ in range(2):
            assert client.post("practice/answers", headers=headers, json=payload).status_code == 200
    for role, count in (("learner", 2), ("editor", 0)):
        report = client.get("me/progress", headers=staff[role]).json()
        assert report["lesson_events"] == report["practice"]["count"] == count
