# Publication policy

## Preconditions

A staff review decision applies to one immutable release UUID and expected version. The application checks the live account and reviewer capability. Approval requires a reviewer distinct from the author and explicit confirmation of English and French review. The human reviewer validates source provenance, scope, translations, currency, licensing and accuracy. Stored metadata alone cannot prove these facts.

Approval and publication both require the latest revision, nonpending reuse, rights evidence, a verification date no later than today, an unexpired review deadline and applicable effective dates. Start dates are inclusive and end dates exclusive in UTC. Legal rules require a start date. Source documents provide the reference itself. Cited content must pin sources. All dependency revisions and their ancestors must be currently visible. Reserved synthetic inventory is testing-only. Exam proposals remain blocked and reviewed baseline 1 remains in force.

## Commit boundary

The editorial transaction acquires the existing advisory write lock before loading the release and checking its version. Publication also requires approved state and the matching independent bilingual approval event. It repeats the evidence checks, supersedes the existing publication if present and appends both audit records in the same transaction. A failed insert rolls back all changes. The unique current-release index remains in force. No automatic activation or scheduling occurs.

## Withdrawal and history

For inaccurate, unsafe or outdated content, a reviewer records a reason and nonblank explanation and confirms withdrawal. Affected content and transitive dependents disappear from new selections. Replacement sources never redirect old pins. Review dependent revisions individually before reissuing them.

Practice reads and grading retain their existing validity checks. Exams retain the [pinned attempt rules](EXAMINATION_ENGINE.md), including invalidation of unsafe questions and the narrow unchanged-replacement exception. Historical totals and learning evidence remain intact. Withdrawal can suppress review material. No snapshot is edited, restored in place or deleted.

## Release boundary

Development workflow approval grants no production publication authority. Keep synthetic material isolated. Independent evidence, licensing, legal, privacy, security, device, accessibility and operational release gates remain open. An active database upgrade requires explicit approval, a verified backup and a restore rehearsal.
