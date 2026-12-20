"""Shared publication vocabulary. No persistence or transport dependencies."""

from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Locale = Literal["en", "fr"]
Kind = Literal[
    "source", "rule", "chapter", "topic", "concept", "lesson", "question", "guide", "specification"
]
Key = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,79}$")]
Text = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=16000, pattern=r"^[^<>\x00]+$"
    ),
]


class Value(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class Translation(Value):
    en: Text
    fr: Text

    def read(self, locale: Locale) -> str:
        return self.en if locale == "en" else self.fr


class Ref(Value):
    key: Key
    revision: int = Field(ge=1, le=2147483647, strict=True)

    @property
    def identity(self) -> tuple[str, int]:
        return self.key, self.revision


class Document(Ref):
    kind: Kind
    position: int = Field(default=1, ge=1, le=1000000, strict=True)
    effective_from: date | None = None
    effective_until: date | None = None
    verified_on: date | None = None
    review_due: date
    reuse: Literal["pending", "original", "licensed", "link_only"] = "pending"
    rights_record: Text | None = None

    def links(self) -> list[tuple[Kind, Ref]]:
        return []

    @model_validator(mode="after")
    def valid_metadata(self) -> Self:
        if self.effective_until and (
            not self.effective_from or self.effective_until <= self.effective_from
        ):
            raise ValueError("Invalid effective interval")
        if self.verified_on and self.review_due <= self.verified_on:
            raise ValueError("Review deadline must follow verification")
        if self.reuse == "link_only" and self.kind != "source":
            raise ValueError("Only source records may be link-only")
        keys = [ref.key for _, ref in self.links()]
        if len(set(keys)) != len(keys) or self.key in keys:
            raise ValueError("Repeated or self reference")
        return self

    def cleared(self, today: date) -> bool:
        return bool(
            self.reuse != "pending"
            and self.rights_record
            and self.verified_on
            and self.verified_on <= today < self.review_due
            and (self.effective_from or self.kind != "rule")
            and (not self.effective_from or self.effective_from <= today)
            and (not self.effective_until or today < self.effective_until)
        )


class Cited(Document):
    sources: tuple[Ref, ...] = Field(min_length=1, max_length=32)

    def links(self) -> list[tuple[Kind, Ref]]:
        return [("source", ref) for ref in self.sources]
