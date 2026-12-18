from datetime import datetime
from typing import Protocol
from uuid import UUID


class Notices(Protocol):
    async def queue(
        self,
        uid: UUID,
        address: str,
        purpose: str,
        token: str,
        digest: str,
        expires: datetime,
        locale: str,
    ) -> None: ...
    async def cancel(self, uid: UUID) -> None: ...


class EmailProvider(Protocol):
    async def send(self, message_id: UUID, address: str, subject: str, body: str) -> None: ...
