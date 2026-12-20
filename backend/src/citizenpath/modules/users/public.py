from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID

Locale = Literal["en", "fr"]
Region = Literal["AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"]


@dataclass(frozen=True)
class Profile:
    id: UUID
    locale: Locale
    region: Region | None
    status: str
    version: int


class Accounts(Protocol):
    async def create(self, locale: Locale) -> Profile: ...
    async def lock(self, uid: UUID) -> Profile | None: ...
    async def transition(
        self, uid: UUID, status: Literal["active", "suspended", "closing"]
    ) -> None: ...
    async def edit(self, uid: UUID, locale: Locale, region: Region | None) -> Profile: ...
