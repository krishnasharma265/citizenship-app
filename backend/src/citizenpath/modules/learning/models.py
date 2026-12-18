from citizenpath.infrastructure.content import Snapshot
from citizenpath.infrastructure.database import Base


class ChapterRevision(Snapshot, Base):
    __tablename__ = "learning_chapter_revision"


class TopicRevision(Snapshot, Base):
    __tablename__ = "learning_topic_revision"


class ConceptRevision(Snapshot, Base):
    __tablename__ = "learning_concept_revision"


class LessonRevision(Snapshot, Base):
    __tablename__ = "learning_lesson_revision"
