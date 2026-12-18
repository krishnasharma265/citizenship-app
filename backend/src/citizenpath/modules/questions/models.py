from citizenpath.infrastructure.content import Snapshot
from citizenpath.infrastructure.database import Base


class QuestionRevision(Snapshot, Base):
    __tablename__ = "questions_question_revision"
