# Learning evidence contract

The [progress engine](PROGRESS_ENGINE.md) consumes authenticated evidence only. Public types live in `modules/progress/public.py`. Producers share a transaction with the recorder. The recorder never commits. No question text, choice, credential, email, government identifier or answer key belongs in an observation.

| Evidence | Immutable origin and identity | Revision and concepts | Outcome and instant |
|---|---|---|---|
| practice | One accepted signed-in turn. UUIDv5 of learner and submission retry UUID | Served question revision UUID and exact concept key/revision pairs | Boolean correctness at first acceptance |
| mock | One question of a safely completed attempt. UUIDv5 of attempt and question revision UUID | Pinned question revision and its exact concept pairs | Boolean correctness at finalization. Unanswered is explicitly incorrect under the pinned mock rules |
| lesson | One learner and published lesson revision. UUIDv5 of learner and the string `lesson:` followed by revision UUID | Lesson revision and its exact concept pairs | Null correctness. Existence means completed at first acceptance |
| Outcome | One immutable COMPLETED attempt, keyed by attempt UUID | Pinned specification revision | Pass flag and percentage at finalization, read through the examination adapter |

All three observation kinds carry an immutable ID, learner UUID, revision UUID, nonempty concept references and an aware instant. The learner scope on Outcome comes from the authenticated query. Neither in-progress nor invalidated attempts contribute evidence. A guest has no durable analytics. Lesson completion is the observation itself. A newer lesson revision needs its own completion.

## Transactions and retries

1. The producer authorizes the operation, checks publication and prepares the event. Practice writes the accepted turn. Examinations writes the score, then submits the full observation batch. Learning validates the revision under the publication lock.
2. The recorder inserts in UUID order with conflict handling. A conflicting insert causes a fresh read of persisted payloads. Exact matches are idempotent. A lesson retry retains its first timestamp. Other payload conflicts raise and roll back the caller's transaction.
3. Database constraints enforce valid correctness and one lesson completion per learner and revision. The update/delete trigger protects history while permitting deletion through account erasure. Faults before commit leave no partial outcome or completion.

Outcome is a read projection of the existing immutable examination record. Duplicating it as a twenty-first answer would distort accuracy and activity. Historical attempts require no backfill. No aggregate state is authoritative.

## Version and privacy boundaries

Stable concept keys support longitudinal grouping. Exact revision pairs recover the original curriculum links. Missing mappings do not imply incorrect responses. Historical counts survive withdrawal, while current-content routes recheck publication. Ownership and account deletion apply to all rows. Avoid exporting learner-level IDs or treating absence of activity as an assessment.

Future analysis can read these facts without editing scores. Any model-derived state would require separate approval, privacy review, versioning and evaluation. No knowledge-space, probabilistic mastery, scheduling or recommendation algorithm is implemented.
