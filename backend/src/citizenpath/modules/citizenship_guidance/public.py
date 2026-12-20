from typing import Literal

from pydantic import Field

from citizenpath.content import Cited, Translation, Value
from citizenpath.modules.legal_content.public import LegalEvidence, OfficialURL


class Step(Value):
    instruction: Translation
    checklist: tuple[Translation, ...] = Field(min_length=1, max_length=40)
    handoff: OfficialURL


class Guide(Cited):
    category: Literal["application", "documents", "examination", "requirements"] | None = None
    evidence: LegalEvidence | None = None
    kind: Literal["guide"]
    title: Translation
    disclaimer: Translation
    steps: tuple[Step, ...] = Field(min_length=1, max_length=50)
