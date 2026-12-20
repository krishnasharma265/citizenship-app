from graphlib import CycleError, TopologicalSorter
from hashlib import sha256
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, model_validator

from citizenpath.content import Document, Key, Value
from citizenpath.modules.citizenship_guidance.public import Guide
from citizenpath.modules.examinations.public import Proposal
from citizenpath.modules.learning.public import Chapter, Concept, Lesson, Topic
from citizenpath.modules.legal_content.public import Rule, Source
from citizenpath.modules.questions.public import Question

Item = Annotated[
    Source | Rule | Chapter | Topic | Concept | Lesson | Question | Guide | Proposal,
    Field(discriminator="kind"),
]


class Bundle(Value):
    schema_version: Literal[1]
    items: tuple[Item, ...] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len({d.key for d in self.items}) != len(self.items):
            raise ValueError("Duplicate external key")
        return self


class Decision(Value):
    action: Literal["submit", "approve", "reject", "withdraw", "publish", "correct", "comment"]
    version: int = Field(ge=1, strict=True)
    reason: Key
    comment: str | None = Field(
        default=None, min_length=1, max_length=1000, pattern=r"^[^<>\x00]+$"
    )
    bilingual: bool = Field(default=False, strict=True)


class Problem(Exception):
    def __init__(self, code: str, key: str | None = None, status: int = 409):
        self.code = code
        self.key = key
        self.status = status
        super().__init__(code)


def parse(payload: object) -> Item:
    return Bundle.model_validate({"schema_version": 1, "items": [payload]}).items[0]


def fingerprint(doc: Document) -> str:
    # Preserve the original canonical encoding of pre-description concept snapshots.
    if isinstance(doc, Concept) and doc.description is None:
        return sha256(doc.model_dump_json(exclude={"description"}).encode()).hexdigest()
    # Absent Phase 9E metadata must not change existing snapshot fingerprints.
    extra = {
        field
        for field in ("classification", "category", "evidence")
        if getattr(doc, field, None) is None
    }
    return sha256(doc.model_dump_json(exclude=extra).encode()).hexdigest()


def acyclic(edges: dict[str, set[str]]) -> None:
    try:
        tuple(TopologicalSorter(edges).static_order())
    except CycleError as exc:
        raise Problem("prerequisite_cycle", str(exc.args[1][0]), 422) from None


def transition(author: UUID, actor: UUID, state: str, action: str) -> str:
    if action in {"approve", "reject", "correct", "publish"} and author == actor:
        raise Problem("independent_review_required", status=403)
    if action == "submit" and author != actor:
        raise Problem("author_required", status=403)
    allowed = {
        ("draft", "submit"): "in_review",
        ("in_review", "approve"): "approved",
        ("in_review", "comment"): "in_review",
        ("in_review", "correct"): "rejected",
        ("approved", "publish"): "published",
        ("approved", "reject"): "rejected",
        ("approved", "correct"): "rejected",
        ("in_review", "reject"): "rejected",
        ("published", "withdraw"): "withdrawn",
    }
    if (state, action) not in allowed:
        raise Problem("invalid_transition")
    return allowed[state, action]


def unique_fields(items: list[tuple[str, object]]) -> dict[str, object]:
    if len(dict(items)) != len(items):
        raise ValueError("Duplicate JSON property")
    return dict(items)
