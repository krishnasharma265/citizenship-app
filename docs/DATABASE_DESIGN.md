# PostgreSQL logical design

## Implemented Phase 2 infrastructure

[Bootstrap](../backend/src/citizenpath/bootstrap.py) constructs one engine and a session factory per application lifespan. Startup makes no network call. The application exposes a bound unit-of-work factory and a bounded probe callable. Shutdown disposes the pool. A connection is checked before reuse. Readiness issues SELECT 1 with an overall timeout, even when waiting for the pool. Normal connection and pool wait limits are independent. See [settings](../README.md).

[Unit of work](../backend/src/citizenpath/infrastructure/unit_of_work.py) opens a fresh AsyncSession with automatic transaction start disabled. Inject the bound factory into the outer use case. Enter it with async with, pass its session to repository adapters and await commit once after all checks. Repositories may flush but never commit. Explicit rollback, exceptions and normal exit without commit discard pending writes. The session context closes even if rollback raises. A completed commit cannot be undone by an exception later. Keep external calls out of the transaction.

Budget process count times pool size plus overflow per process, reserving connections separately for migration and operations. Defaults are five retained and five additional per process, with five seconds for pool wait and three for connection setup. Tune with load evidence. The original Phase 2 foundation contained no business tables. See the later physical schema sections.

## Migration contract

[Async Alembic environment](../backend/migrations/env.py) loads credentials through settings and opens a disposable NullPool engine. It bridges Alembic operations through run_sync. Offline mode selects the PostgreSQL dialect. Future features define their own mappings against [Base](../backend/src/citizenpath/infrastructure/database.py). Explicitly import each mapping module in env.py before reading Base.metadata. Avoid table creation during imports.

From backend with a dedicated migration URL in CITIZENPATH_DATABASE_URL run uv run --locked alembic heads and current separately. When a real model is approved, generate a revision with alembic revision --autogenerate -m followed by a quoted description. Inspect the parent, SQL, indexes, data impact and downgrade. Reject empty scripts and branches. Test upgrade head and check against a disposable database. Apply once through a release job with schema ownership. Runtime roles should lack DDL rights. The initial history was empty. The first two migrations now cover identity and content.

## Future logical schema

Blueprint only. One database and Alembic history. Use module-prefixed tables, one writer per table and SQLAlchemy mappings inside the owner. Names below are logical. UUID primary keys unless a composite key is specified. Timestamps are timezone-aware UTC instants. Civil dates use DATE with documented jurisdictional interpretation. Use explicit foreign keys inside modules and stable cross-owner identity or immutable revision references where indicated. No cross-feature cascade deletes.

```mermaid
erDiagram
    USER_ACCOUNT ||--o| CREDENTIAL : authenticates
    USER_ACCOUNT ||--o{ SESSION : holds
    USER_ACCOUNT ||--o{ ATTEMPT : starts
    USER_ACCOUNT ||--o{ OBSERVATION : earns
    SOURCE ||--o{ EVIDENCE_REVISION : versions
    EVIDENCE_REVISION ||--o{ QUESTION_REFERENCE : supports
    QUESTION_REVISION ||--|{ QUESTION_REFERENCE : cites
    QUESTION_REVISION ||--|{ CHOICE : offers
    EXAM_SPEC ||--o{ ATTEMPT : governs
    ATTEMPT ||--|{ ATTEMPT_ITEM : pins
    QUESTION_REVISION ||--o{ ATTEMPT_ITEM : used
    ATTEMPT_ITEM ||--o| ANSWER : receives
```

The diagram covers core relationships. Tables below expand the remaining entities. A reference to a user means a foreign key to users. A pinned question, specification or evidence revision is protected against deletion while referenced. Event origin IDs and audit targets are logical references only. Cross-owner integrity does not permit arbitrary cross-owner queries.

| Owner | Entities and key constraints |
|---|---|
| users | user_account(id, status, locale, region, created_at, version). erasure_request(user_id unique, state, checkpoint, requested_at). Retain only an approved pseudonymous completion receipt after deletion. |
| authentication | credential(user_id PK, normalized_email unique, password_hash, verified_at), session(id, user_id, digest unique, last_seen_at, expires_at, revoked_at), action_token(digest PK, user_id, purpose, expires_at, consumed_at), role_grant(user_id, role unique per pair), staff_factor(user_id, encrypted_secret, last_used_step). |
| legal_content | source(id, canonical_url, authority, locator). evidence_revision(id, source_id, revision, claim_scope, checked_at, effective_from, effective_until, review_due, permission_record, decision, reviewer_id). Unique source and revision. Date windows are half-open. Unknown applicability blocks any rule use. |
| learning | concept(id, stable_key unique), lesson_revision(id, lesson_id, revision, locale, body, sequence), lesson_concept(lesson_revision_id, concept_id). No model weights. |
| questions | question_revision(id, question_id, revision, concept_key, locale, region, pool, prompt, explanation), choice(id, revision_id, ordinal, text, is_correct). Unique ordinal per revision. At publication enforce a valid choice set and exactly one correct option. practice_submission(id, user_id, revision_id, choice_id, correct, submitted_at). |
| examinations | exam_spec(id, revision, locale, item_count, duration_seconds, threshold), attempt(id, user_id, spec_id, state, started_at, deadline, finalized_at, score, version), attempt_item(attempt_id, position, revision_id, question_id), answer(attempt_id, position, choice_id, saved_at). Unique position and stable question per attempt. Enforce choice membership via composite keys including revision ID on answers and choices. |
| progress | observation(id, user_id, kind, origin_id, concept_key, revision_id, outcome, occurred_at). Unique kind and origin per user. Lesson origin is revision ID, practice origin is submission ID, mock origin is attempt ID. Aggregate from observations initially. |
| citizenship_guidance | guide_revision(id, guide_id, revision, locale, title), guide_step(guide_revision_id, position, text, official_url), unique step position. |
| administration | audit_entry(id, actor_ref, action, target_type, target_id, reason_code, occurred_at, correlation_id). Append only for runtime. |
| notifications | delivery(id, user_id, action_token_digest, template, encrypted_envelope, dedupe_key unique, state, due_at, lease_token, lease_until, attempts, expires_at, provider_ref). No long-term token bodies. |

## Revisions and consistency

Content owners add author, reviewer, rights decision, review deadline, publication state, published timestamp and optimistic version to released records. Each of lessons, questions, specifications and guides has its own reference table pairing revision and evidence revision IDs. Require at least one approved reference at publication. Unique stable ID, locale and revision number for learner content. One current release per stable ID and locale via a partial unique index. Separate supersession from withdrawal. Lock referenced releases in stable ID order during publish and finalization, with withdrawal taking conflicting locks. Expiry checks use current time.

For retryable authenticated create commands keep owner-local request records keyed by actor, operation and idempotency key with canonical body hash, resource ID and expiry. Insert in the same transaction. Never cache leaked answers or expired references. Concurrent writes serialize per attempt. Require a nonnegative score at most the pinned item count and a threshold within that range. Enforce cross-row invariants in the locked owner transaction. See [flows](architecture/SYSTEM_FLOWS.md).

## Read models and lifecycle

Use a stable concept key exported by learning at authoring time. The publication workflow checks the key through learning before passing it to questions. Keep retired keys for historical aggregation. Each answer records the selected choice only. The final score and timestamp are authoritative on the attempt. The progress observation stores an immutable summary and links to the attempt for authorized review.

A new attempt starts open and can transition once to scored, timed_out or invalidated. Timed-out attempts keep their score and completion reason. Invalidated attempts carry no score or progress observation. A later safety withdrawal can suppress review material without changing a previously recorded outcome.

## Operations

Index published lists by locale and stable key, questions by pool, locale, region and concept, attempts by user and start time, observations by user, kind and time, and pending deliveries by due time. Partial indexes on open deadlines and expired leases support sweepers. Check query plans against representative fixtures. No vector or analytics database.

Use expand, backfill in bounded batches, switch readers, then contract after the rollback window. Review generated Alembic changes manually, test upgrades on populated staging copies with synthetic data and rehearse restoration before destructive changes. Run one migration job with a dedicated role. Back up encrypted data and test point-in-time recovery and erasure replay. [Security gates](SECURITY.md) apply.

## Deferred conceptual relationships

No tables now. Residency may later own a calculation with many status and absence intervals and one policy version, preferably transient. Eligibility may reference that calculation and reviewed policy IDs without duplicating sensitive inputs. Payments would own orders with integer minor units and currency, multiple provider attempts and unique provider event IDs, plus entitlement changes linked to orders. Revisit consent and retention before persistence.

## Phase 3 physical schema

Revision 39be6d18f7f2 supersedes the planned identity rows above. No learning or application data is collected.

| Owner | Implemented relations |
|---|---|
| users | users_account with UUID, locale, optional region, version and pending, active, suspended or closing state. Closing timestamp indexes the deletion queue. |
| authentication | auth_credential has unique lowercase email, Argon2id hash, verification time, role, encrypted optional factor and last accepted step. auth_session holds role snapshot, absolute and idle expiry and revocation. auth_refresh retains used digests by session. auth_action binds expiring digest to purpose. auth_throttle stores keyed buckets. |
| notifications | notifications_delivery has unique action digest, encrypted envelope, attempt count, state, due time and lease fencing token. |

Account locks serialize token consumption, session changes and account closure. Refresh history cascades only within authentication. Erasure explicitly removes notification and authentication records before deleting the user. Closing workers use skip-locked selection. Delivery claims use separate short transactions before and after network I/O. Processing is at least once. A provider acceptance followed by a worker crash can cause duplicate mail.

Upgrade with the API and worker stopped for first deployment. Check a single head and run alembic check. Downgrade to base drops all account and outbox data. Use disposable databases only for downgrade tests.

## Phase 4 physical schema

Revision 980d51d34974 follows 39be6d18f7f2. Twelve tables implement the [content model](architecture/CONTENT_MODEL.md). The planned normalized option and translation rows are represented as frozen nested JSONB in this phase.

| Owner | Tables |
|---|---|
| Administration | publication_identity, publication_release, publication_dependency, publication_audit |
| Legal content | legal_content_source_revision, legal_content_rule_revision |
| Learning | learning_chapter_revision, learning_topic_revision, learning_concept_revision, learning_lesson_revision |
| Questions | questions_question_revision |
| Citizenship guidance | citizenship_guidance_guide_revision |

The release ledger uses a globally unique external key, unique key and revision pair, partial unique current publication, reviewer separation checks and indexes for pool, state, order, review dates, reverse dependencies and audit targets. Payload, dependency and audit records are protected by PostgreSQL triggers. Stable actor UUIDs are historical references with no user foreign keys. Account erasure therefore cannot delete release history. Review staff audit retention separately.

A unit of work controls imports and actions. Dry-run flushes and rolls back. PostgreSQL sequence values may advance without a committed row. Separate editorial transactions revalidate references and versions under the publication lock. Effective and review cutoffs use calendar dates evaluated in UTC. A recursive query blocks descendants independently of background workers.

Use alembic upgrade head, current and check before enabling staff traffic. Downgrade to 39be6d18f7f2 removes all publication and educational data, including audit history. Rehearse only on disposable copies. Preserve production backups.

## Phase 5 implemented practice schema

Alembic `2eb0f5165dd5` follows `980d51d34974`. Apply before API and worker rollout. Downgrade drops all three new tables and their data.

- Questions owns `questions_practice_session`. A row has either an account FK or a guest token digest, a locale, bounded size, UTC start and nullable completion. The learner/start/id index supports history and guest pruning.
- `questions_practice_turn` uses a composite session and immutable question revision PK plus a unique ordinal per session. JSONB stores shuffled indices into the frozen translated options. The first unanswered ordinal is current. The nullable unique submission UUID, choice proof, timestamp and learner-only correctness share that row. Completion commits with the last answer. Session deletion cascades to turns.
- Progress owns `progress_observation`. The submission UUID doubles as event PK and origin, replacing a second origin column. One practice event retains all exact concept key/revision pairs in JSONB, a question revision UUID, learner, outcome and UTC time. Index by learner, evidence and time. Revision IDs are logical references in progress. Questions retains the physical FK. Erasure cascades from the account to sessions and observations.

The caller locks the account for authenticated access, then the owned session row. The shared publication advisory lock protects pinned reads against exclusive editorial changes through transaction end. The recorder uses the same SQLAlchemy session and never commits independently. Identical events have one effect and conflicting payloads abort. No timed exam schema or derived mastery state is involved.

## Phase 6 examination persistence

Revision `6bb9e08194f5` follows `2eb0f5165dd5`. Run before starting the upgraded API or worker. Downgrade destroys attempts, pins and mock evidence. Back up and verify recovery first.

- `examinations_attempt` has a UUID primary key, cascading account FK, unique learner and creation key, locale, specification JSONB, UTC start and deadline, optimistic version, state, answer map, finalized time and result JSONB. A partial deadline/id index covers IN_PROGRESS. State checks require a score document only for COMPLETED.
- `examinations_item` has a composite attempt/position key, distinct identity and distinct revision per attempt, an FK to the immutable question snapshot and a JSONB array of ordered choice UUIDs. Triggers freeze item updates, guard deletion outside parent removal, and reject changes to terminal attempts, specification, identity or timing. Account erasure cascades through attempts to pins.
- The initial proposed separate specification and answer tables become an immutable specification snapshot and a small mutable revision-to-choice map. This preserves old rule values and supports a single attempt lock. Updating a choice rewrites the bounded map. Option membership is validated by the service. No answer keys or explanations are copied into attempt rows.
- `progress_observation` now accepts mock evidence. Each event is unique to one attempt/revision pair and carries exact concept references. No parallel practice event is emitted.

See [transaction sequence](architecture/EXAMINATION_ENGINE.md).

## Phase 7 evidence and reporting

Migration `9ec0039a5560` follows `6bb9e08194f5`. The existing progress_observation table now stores lesson completion with null correctness. A check requires nonempty concepts and non-null correctness on practice and mock answers. Partial uniqueness on learner and lesson revision plus deterministic event IDs protects concurrent completions. A trigger blocks rewriting or directly deleting evidence while the account exists. Account deletion still cascades. Downgrade removes lesson evidence, the trigger and new indexes and restores the prior correctness constraint. Back up first.

The learner/time/id index serves bounded activity windows. The earlier evidence-kind index remains. A partial learner/finalized index covers COMPLETED examination outcome queries. Outcomes come from immutable examination results without duplicating events. Batches insert in deterministic ID order with one conflict reconciliation query when needed. Every producer retains its existing unit of work. No aggregate tables, cross-module updates or backfills were added.

The [evidence contract](architecture/LEARNING_EVIDENCE_CONTRACT.md) defines identity, transaction and erasure semantics. [Analytics](architecture/PROGRESS_ENGINE.md) describes the hierarchy and time-window projections.

## Phase 9B editorial history

Migration d89ad423c712 follows 9ec0039a5560. It adds nullable request_id (UUID) and outcome (string) to publication_audit. Historical immutable rows are left untouched. Resource key and revision are resolved through the immutable release foreign key. The same transaction appends an event for each created or transitioned release, including supersession. Dry runs roll back. Unchanged imports do not append duplicate events. Failed requests produce no committed mutation. The request log carries the HTTP outcome. Downgrading discards the new correlation and outcome columns.

Concept descriptions use the existing feature-owned JSONB snapshots. The fingerprint excludes a missing description to preserve pre-9B import identity. No hierarchy, completion, question or evidence keys were changed. Revision edits use consecutive immutable snapshots. The staff index searches both title translations, returns bounded pages and computes dependency visibility on read. Profile the JSON search and recursive visibility query against representative volumes before increasing limits.

## Phase 9C examination proposals

Upgrade order is `9ec0039a5560` → `d89ad423c712` (nullable audit correlation and outcome) → `f281ba374a29`. The latter extends publication_identity_kind_check with specification and adds examinations_proposal with a release_id primary key referencing publication_release and a required JSONB document. The publication_frozen trigger rejects updates and deletes. Downgrade reinstates the old constraint first and fails if specification identities exist. Attempt and question tables are unchanged.

Before upgrading an existing environment, check the current revision, constraint name and any collision with reserved key canada-mock. Obtain explicit approval and a verified restorable backup before changing the active mobile database. Rehearse on a restored copy. Upgrade before starting the new code and run `alembic check`. Never discard editorial history to force a downgrade.

## Phase 9D independent approval

Migration ae9d20fe2310 follows f281ba374a29. It extends publication_release_state_check with approved and requires a reviewer in that state. The existing reviewer/author inequality, unique published key and frozen snapshot triggers remain. New nullable publication_audit columns store previous_state, reviewer, comment and bilingual. Historical audit records remain untouched. The release UUID resolves the stable key and revision. The approved queue uses the existing state index. No learner tables or exam rules change.

Rehearse upgrades on a restored copy. A destructive downgrade is refused to preserve append-only review evidence. Plan backup, restore and reconciliation before an authorized upgrade. Never run the migration against an active database without explicit approval.

## Phase 9E legal evidence

No migration. Alembic head remains ae9d20fe2310. Existing legal source, rule and citizenship guide JSONB snapshots hold classification or category and the evidence object. Absent new fields are excluded from historical fingerprint calculation. No backfill, synthetic verification or changes to release, attempt or learner tables. Revision history joins through the existing stable key. Reviewer identity, attestation, timestamp, action and comments remain in the frozen editorial audit trail. Source impact follows publication_dependency from the exact release through a recursive deduplicated query. Verification status and the reverification queue are evaluated at read time.

## Phase 9F import receipts

Migration b9f14ec31501 follows ae9d20fe2310. It adds publication_import_event keyed by (import_id, final), allowing one preview and one terminal event. The actor/time index supports scoped history. The existing publication_frozen trigger prevents updates and deletes. Downgrade refuses to discard receipt history.

Each row stores the actor, timestamp, correlation UUID, SHA-256 digest, format, schema version, content selection, policy, outcome, editorial audit watermark and a JSONB result with counts and applicable created revision IDs. Files and row-level diagnostic bodies are excluded. Draft and publication_audit inserts share the success receipt transaction. The existing advisory lock serializes import and editorial decisions. No learner or attempt schema changes. Rehearse restore and migration on a copy and obtain explicit approval before changing any active database.

## Phase 9G · ca907ac017ab after b9f14ec31501

Extend auth_credential_role_check for administrator. New users_account rows receive UTC registered_at via the application. Legacy rows remain null. Add timestamp indexes for registrations, observations, practice and exam starts, publication audit, import receipts and administration events.

administration_event uses UUID id, actor and request_id, timestamp at, action, resource, previous, reason and outcome. Detached identifiers preserve evidence through account deletion. The publication_frozen trigger rejects row updates and deletes. See [retention controls](architecture/AUDIT_LOG_POLICY.md). Downgrade refuses destructive removal. Active migration requires separate authorization, verified backup, restore rehearsal and index lock planning.

## Phase 9H rehearsal

Head remains ca907ac017ab. Empty upgrades, historical schemas, transaction failure recovery and two isolated restores are documented in the [migration report and active migration procedure](testing/DATABASE_MIGRATION_REPORT.md). A read-query correction reuses the recursive unavailable revision set. No new table, index, data rewrite or active migration.
