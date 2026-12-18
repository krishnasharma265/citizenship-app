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
