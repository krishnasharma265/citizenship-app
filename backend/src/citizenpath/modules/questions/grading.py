"""Choice identities derive only from immutable revision and original option index."""

from uuid import UUID, uuid5

from citizenpath.content import Locale

from .public import Question


def grade(
    question: Question, revision: UUID, choice: UUID | None, locale: Locale
) -> dict[str, object]:
    choices = {uuid5(revision, str(i)): o for i, o in enumerate(question.options)}
    if choice is not None and choice not in choices:
        raise ValueError("Unknown option")
    key = next(k for k, o in choices.items() if o.key == question.correct)
    return {
        "correct": choice == key,
        "correct_answer": {"id": key, "label": choices[key].label.read(locale)},
        "explanation": question.explanation.read(locale),
        "verified_on": question.verified_on,
    }
