from dataclasses import dataclass
from uuid import UUID

from citizenpath.modules.users.public import Profile


class Denied(Exception):
    """Credentials, token or lifecycle state did not authorize the operation."""


class Reused(Denied):
    """Persist family revocation before rejecting this request."""


@dataclass(frozen=True)
class Actor:
    profile: Profile
    session_id: UUID
    role: str

    def permits(self, capability: str) -> bool:
        return capability in {
            "self:read",
            "self:edit",
            "self:delete",
            "sessions:manage",
        } or capability in {
            "editor": {"content:write"},
            "reviewer": {"content:approve"},
            "auditor": {"audit:read"},
            "administrator": {"accounts:manage", "analytics:read"},
        }.get(self.role, set())


@dataclass(frozen=True, repr=False)
class Tokens:
    access: str
    refresh: str
    remaining: int
