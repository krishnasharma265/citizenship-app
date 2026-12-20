"""Editorial proposals never become executable exam policy through publication."""

from datetime import date
from typing import Literal, Self

from pydantic import Field, model_validator

from citizenpath.content import Cited, Locale, Value


class Specification(Value):
    revision: int
    count: int = Field(gt=0)
    duration_seconds: int = Field(gt=0)
    threshold: int = Field(gt=0)
    languages: tuple[Locale, ...]
    formats: tuple[str, ...]
    policy: Literal["distinct_random_mock"]
    effective_from: date
    effective_until: date | None = None
    sources: tuple[str, ...]
    status: Literal["published", "draft", "retired"]

    def available(self, today: date, locale: Locale) -> bool:
        return (
            self.status == "published"
            and self.effective_from <= today
            and (self.effective_until is None or today < self.effective_until)
            and locale in self.languages
            and self.threshold <= self.count
        )


CURRENT = Specification(
    revision=1,
    count=20,
    duration_seconds=2700,
    threshold=15,
    languages=("en", "fr"),
    formats=("multiple_choice", "true_false"),
    policy="distinct_random_mock",
    effective_from=date(2026, 12, 18),
    sources=("B4", "B"),
    status="published",
)


class Proposal(Cited):
    kind: Literal["specification"]
    key: Literal["canada-mock"]
    count: int = Field(gt=0, le=2147483647, strict=True)
    threshold: int = Field(gt=0, le=2147483647, strict=True)
    duration_seconds: int = Field(gt=0, le=2147483647, strict=True)
    languages: tuple[Locale, ...] = Field(min_length=1, max_length=2)
    formats: tuple[Literal["multiple_choice", "true_false"], ...] = Field(
        min_length=1, max_length=2
    )
    policy: Literal["distinct_random_mock"]
    effective_from: date

    @model_validator(mode="after")
    def boundaries(self) -> Self:
        if self.threshold > self.count or self.review_due <= self.effective_from:
            raise ValueError("Invalid threshold or review window")
        for values in (self.languages, self.formats):
            if len(values) != len(set(values)):
                raise ValueError("Repeated selection")
        return self
