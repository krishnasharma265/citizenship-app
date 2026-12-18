import asyncio
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from pathlib import Path
from uuid import UUID

from cryptography.fernet import Fernet


@dataclass
class MemoryEmail:
    messages: list[tuple[str, str, str]] = field(default_factory=list, repr=False)

    async def send(self, message_id: UUID, address: str, subject: str, body: str) -> None:
        self.messages.append((address, subject, body))


@dataclass
class DevelopmentEmail:
    """Local encrypted mailbox. Never print credentials into process logs."""

    directory: Path
    cipher: Fernet

    async def send(self, message_id: UUID, address: str, subject: str, body: str) -> None:
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        data = self.cipher.encrypt(f"{address}\n{subject}\n{body}".encode())
        await asyncio.to_thread((self.directory / str(message_id)).write_bytes, data)


@dataclass
class SMTP:
    host: str
    port: int
    username: str
    password: str = field(repr=False)
    sender: str

    async def send(self, message_id: UUID, address: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["To"] = address
        message["From"] = self.sender
        message["Message-ID"] = f"<{message_id}@{self.sender.split('@')[-1]}>"
        message["Subject"] = subject
        message.set_content(body)

        def deliver() -> None:
            with smtplib.SMTP_SSL(
                self.host, self.port, context=ssl.create_default_context(), timeout=10
            ) as smtp:
                smtp.login(self.username, self.password)
                smtp.send_message(message)

        await asyncio.to_thread(deliver)
