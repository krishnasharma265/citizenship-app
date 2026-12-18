from citizenpath.infrastructure.content import Snapshot
from citizenpath.infrastructure.database import Base


class GuideRevision(Snapshot, Base):
    __tablename__ = "citizenship_guidance_guide_revision"
