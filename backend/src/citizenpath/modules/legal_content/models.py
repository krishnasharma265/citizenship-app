from citizenpath.infrastructure.content import Snapshot
from citizenpath.infrastructure.database import Base


class SourceRevision(Snapshot, Base):
    __tablename__ = "legal_content_source_revision"


class RuleRevision(Snapshot, Base):
    __tablename__ = "legal_content_rule_revision"
