# Decision register

2026-12-18 · [Architecture](ARCHITECTURE.md) · [Progress](PROGRESS.md)

| ID | Status | Decision and consequences |
|---|---|---|
| D01 | Owner confirmed | Canada exclusively. Stop broad market research. Preserve previous country research as context. No international routing or country abstractions. |
| D02 | Approved in D08 | Feature-first modular monolith with Clean Architecture. In-process calls and one release simplify consistency. Independent scaling and fault isolation are limited. |
| D03 | Proposed initial stack | Python for domain policies and tests, FastAPI for typed HTTP contracts, PostgreSQL for constraints and transactions, SQLAlchemy for mappings and unit of work, Alembic for ordered upgrades, Pydantic Settings for startup validation, Docker for repeatable environments and Pytest for layered verification. Pin supported versions after review. |
| D04 | Original pilot proposal, mobile scope updated by D16 | Free adult study pilot, same-origin browser and English first. Smaller initial scope leaves French launch, native mobile and offline synchronization unresolved. |
| D05 | Proposal | Synchronous data access, atomic progress and a PostgreSQL-backed delivery worker avoid extra services. Monitor lock waits, retries and polling overhead. |
| D06 | Required safeguard | Research is evidence awaiting review. No unverified rule may drive eligibility. No MVP assessment, payments or advanced AI integration. |
| D07 | Architecture approved in D08 | Phase 8H stabilization authorized under D23. Public release requires separate approval. |

## Decisions still needed

| When | Decision owner and issue |
|---|---|
| Before Phase 8H | Product owner approves the next scope and acceptance criteria. Pilot audience, access and browser assumptions remain open. Engineering still needs production email, hosting and capacity decisions. |
| Before real content | Editorial and legal reviewers approve source register workflow, rights, review periods, official referral policy, original exam material and corrections. |
| Before public pilot | Owner resolves [potential brand confusion](research/competitors/MARKET_GAPS.md), accessibility, French support, privacy, retention, residency of data, service targets and incident responsibilities. |
| Separate later approval | Payment model, calculation and screening scope, policy verification, AI evaluation and use of learner history. |

No sign-off is recorded. Append a dated decision referencing the reviewed blueprint revision and any conditions. Do not infer approval from document creation.

## 2026-12-18 — D08 approved architecture and Phase 1 authorization

The product owner approved the architecture in the Phase 1 request and authorized the Canadian backend foundation only. This supersedes the earlier pending architecture status. G1 is split to defer PostgreSQL, migrations, readiness and recovery work until separately authorized. D04 product assumptions and release gates remain open. No deployment or Phase 2 authorization.

## D09 — Phase 1 implementation choices

Use Python 3.14 and uv with a committed backend/uv.lock for editable local installation and a non-editable runtime image. Direct runtime dependencies are FastAPI, Uvicorn and Pydantic Settings. Compose provides local environment interpolation. The application reads process values without automatically loading files. Each factory invocation owns a logger and immutable settings. Emit allowlisted request metadata and disable raw access logs in supplied launch commands. The trade-off is less diagnostic detail on unhandled errors. Review redacted diagnostics before production.

Phase 1 has only an API boundary and composition root. Introduce domain packages with their first approved business use case. Existing blueprint status labels reflect the original review snapshot. D08 governs current authorization.

## D10 — 2026-12-18 · Phase 2 authorized and implemented

The owner's explicit Phase 2 requirement supersedes the synchronous session recommendation in [architecture](ARCHITECTURE.md) and D05. SQLAlchemy 2.0 with asyncpg lets FastAPI await database I/O. Sessions are confined to one task and use case. Never share them across concurrent tasks. Pool and transaction lifetimes require explicit cleanup.

PostgreSQL 17 is the local and CI baseline. Defaults cap each process at ten simultaneous pooled connections. Readiness is bounded and tests connectivity only. A single separate Alembic command owns schema upgrades, never application startup. No business revision until a real feature needs one. The Compose project is for development. Production role separation, certificates, backup validation and sizing are open. Phase 3 is outside this authorization.

## D11 — 2026-12-18 · Phase 3 account services

The owner authorized users, authentication and the minimum transactional mail pipeline. The visible request ended at module-owned SQLAlchemy models. The existing blueprint supplied the remaining defaults. No unrelated modules or external communications were authorized.

Use bearer JWTs and rotating opaque refresh cookies in place of the earlier cookie-only proposal. Each request checks PostgreSQL for session and user state. This deliberately trades stateless operation for immediate revocation. One login creates one session family. Concurrent refreshes are serialized and reuse revokes that family. Clients must serialize refreshes.

One constrained role per account provides named capabilities. No HTTP privilege changes or staff enrollment. A pre-provisioned second factor is mandatory for staff. A closing account row is the durable deletion request. With only three participating owners, the worker deletes their rows atomically. Revisit checkpoints when more owners arrive. The API and worker share one Docker image. Alembic reads only database settings.

## D12 — 2026-12-18 · Canadian content and question bank

The owner authorized bilingual educational material, the question bank, legal source records, general guidance, minimum editorial controls and imports only. The English-only pilot assumption no longer governs the content model. English and French publish atomically. Attempt workflows, progress, payments, AI and personalized eligibility remain deferred.

Use eight module-owned typed snapshots and a common release ledger. JSONB keeps translated choices, answers and steps consistent as one reviewed unit. Indexed dependency rows pin exact revisions. This trades independent translation releases and SQL-level validation of nested fields for simpler publication and history. Superseding a dependency blocks public descendants until repinned. A single advisory lock serializes infrequent editorial writes. Revisit with measured contention. No new dependencies or services were added.

Draft creation is consolidated into authenticated batch import, including one-item bundles. Body versions protect transitions and a canonical fingerprint governs replay. The [content model](architecture/CONTENT_MODEL.md) records these refinements to the early blueprint. No official exam bank, legal determinations or production licensing clearance is implied.

## Implemented boundaries through Phase 4

These clarify the earlier proposals and record the implementation choices behind D09–D12.

- **Composition and persistence.** D09–D10 establish the D03 stack and supersede D05 synchronous access. Bootstrap wires module contracts and lifespan resources. Feature modules own mappings in one [migration history](DATABASE_DESIGN.md). A use case owns the async unit of work, commits explicitly and rolls back unfinished work on exit. Repositories cannot commit independently.
- **Identity and delivery.** D11 pairs refresh cookies with CSRF checks. Store token digests for validation. Delivery requires a recoverable secret, so the same transaction queues an encrypted, expiring envelope in PostgreSQL. Worker leases and bounded retries permit crash recovery without a separate broker. See [system flows](architecture/SYSTEM_FLOWS.md).
- **Publication integrity.** D12 supersedes D04 for content languages. Immutable revisions and audit records preserve review history. Publication state has a separate concurrency version. Authorized changes and audit entries commit together. Readers check current dependencies without taking the editorial lock. Withdrawal blocks subsequent selection but cannot recall delivered responses.
- **Learner access.** The [API](API_DOCUMENTATION.md) exposes only the practice projection of the question bank. Explicit pool selection keeps mock inventory internal and answer keys out of learner responses. Concept dependencies express curriculum structure only. Learner history and mastery inference remain outside the publication model.

## D13 — 2026-12-18 · Phase 5 Canadian practice

The owner authorized bilingual practice and minimum observation recording with isolated fixtures. This supersedes D12's practice deferral. No change to publishing, licensing, translation, legal verification or public launch gates.

- Questions owns session orchestration and deterministic grading. The publication catalog implements the practice bank contract. PostgreSQL selects distinct current practice revisions randomly after filtering. Require the requested count to avoid silent shortening. Measure random sorting and recursive visibility before replacing them with a sampling index.
- Pin immutable revision IDs and a shuffled permutation per turn. Advance sequentially and complete on the last answer. Shared publication locks prevent editorial races during feedback. Even a superseded pin requires restarting if encountered again. This conservative practice policy avoids deciding whether superseded material remains safe.
- Reuse the signed-in account lock, session row lock and unit of work. Derive a submission UUID from learner or guest session and retry key. One event covers every linked concept. Questions depends only on the progress public recorder. Recompute feedback on valid replay to avoid retaining answer keys.
- Guest continuity and replay protection require short-lived operational state. Use a two-hour bearer token lifetime and existing worker cleanup. Keep history and outcome evidence exclusive to accounts. These limits and the 50-question maximum are operational defaults, independent of official exam requirements.

## D14 — 2026-12-18 · Phase 6 independent Canadian mock examinations

The owner authorized the mock workflow and mock progress evidence. [B4 and B](research/legal/SOURCES.md) support the simulation parameters. Code-reviewed, effective-dated specification revisions are copied into each attempt. Product activation dates do not establish legal commencement. Content approval remains independent.

Examinations owns lifecycle and scoring policy. Questions owns mock selection, presentation and feedback through an explicit contract. The existing publication catalog checks permissions for use of pinned content. Only unchanged superseded payloads backed by a current approved replacement remain safe. Practice keeps its stricter current-only policy.

Use normalized immutable question pins, an attempt-wide answer map and one optimistic version. This serializes saves and bounds recovery complexity. Server database time after locking controls the cutoff. The existing worker settles due attempts and shares the manual submission path. Results and one observation per revision commit atomically. No external scheduler or new dependency was added. [Engine rationale](architecture/EXAMINATION_ENGINE.md).

## D15 — 2026-12-18 · Phase 7 learner progress and analytics

The owner authorized deterministic progress reporting, missed practice prompts and lesson completion. A completion observation is the single durable record of completing a published revision. Existing immutable exam outcomes provide pass metrics while the individual mock observations supply answer metrics. The exam recorder now batches observations in the original transaction.

Use indexed date-window reads and pure calculations. This avoids lost counter updates, reconciliation jobs and historical backfills at the cost of per-request computation. Resolve historical concepts through their original parent links. Use today's published curriculum for coverage and lesson denominators. Compose questions and progress at the HTTP application boundary to avoid reverse dependencies.

The 90-day default, 366-date cap, local calendar policy, configurable accuracy bands and readiness thresholds are product assumptions documented in the [progress engine](architecture/PROGRESS_ENGINE.md). They carry no statistical or legal validation. No adaptive inference was authorized.

## D16 — 2026-12-18 · Phase 8A Android and iOS foundation

The owner approved Flutter and Dart for a Canada-only bilingual mobile client. This supersedes D04's open native-client question for foundation work. It leaves browser delivery, release approval and later business features open. The backend and research remain unchanged.

Use feature-first presentation and scoped Riverpod injection, GoRouter destinations, Dio with explicit cancellation, a Flutter Secure Storage port and generated en/fr localization. Keep global provider definitions immutable. Flutter 3.50.3 uses material_ui for the Material design library. The generated localization classes require intl. The [mobile architecture](architecture/MOBILE_ARCHITECTURE.md), [directory map](architecture/MOBILE_FOLDER_STRUCTURE.md) and [design system](architecture/DESIGN_SYSTEM.md) define the boundaries.

Use a manual development-only liveness check, offline startup, release HTTPS validation and session-only display preferences. The provisional app identifiers and independent trail mark need owner review before release. No production origin, credentials or authentication protocol was introduced. Before Phase 8C agree on the next slice and reconcile native credential handling with the backend cookie, CSRF and Origin requirements.

## D17 — 2026-12-19 · Phase 8B learner authentication

The owner authorized bilingual onboarding and learner authentication through Phase 8B. Reuse the signed browser context and rotating cookies in an explicit native adapter. Restrict credential persistence to the refresh secret scoped by environment and exact origin. Require the pending account password for resend to limit unsolicited invalidation. Use explicit link or token paste while identifiers remain provisional. See [mobile authentication](MOBILE_AUTHENTICATION.md). Phase 8C and release remain separate decisions.

## D18 — 2026-12-19 · Phase 8C home and learning

The owner authorized home, public study and authenticated completion through Phase 8C. Use the existing [public content and owner-scoped progress APIs](API_DOCUMENTATION.md). Guest access is confined to published learning routes. The server controls publication, revision currency, aggregate counts and weak-area classification. Fetch current lesson details and exact source pins before rendering. Never substitute demo content for empty or unavailable inventory.

Use activity for the greeting, the default UTC reporting window for summaries, and in-memory session history for continuing a lesson and displaying individually confirmed completions. Keep cross-device aggregate reporting server-owned. Extend automatic 401 recovery to the idempotent exact-revision completion PUT only. Retain Origin, CSRF and single-flight rotation. Practice and mock destinations remain navigation placeholders. Phase 8D, new contracts and release require separate decisions.

## D19 — 2026-12-19 · Phase 8D practice

The owner authorized the [bilingual practice client](../mobile/README.md) and isolated development inventory. Use the [Phase 5 contract](API_DOCUMENTATION.md#phase-5-practice) for selection, option order, grading, continuation, history and observations. Only the server determines correctness. Use the existing catalogue filters, authentication lifecycle and protected write transport. Do not automatically replay creation. Bind each grading retry to its original session, revision, choice and UUID. Discard guest credentials on exit or expiry and keep authenticated results isolated by login generation.

Reserve synthetic8d- content keys for testing. Block ordinary imports and approvals and exclude those keys transitively from non-testing publication reads. The fixture uses the standard editor submission and independent reviewer approval flow in an isolated test database. No production approval, legal verification or licensing decision follows from test metadata. Mock interfaces, release and Phase 8E require separate authorization.

## D20 — 2026-12-19 · Phase 8E timed mock interface

The owner approved bilingual, authenticated mock examinations. Phase 8D regressions and the existing specification were checked. [IRCC evidence B4 and B](research/legal/SOURCES.md) reconfirmed the existing format, timing, language options and pass threshold. The [Phase 6 engine](architecture/EXAMINATION_ENGINE.md) and its per-attempt snapshots remain authoritative. The mobile app derives instructions from the published server configuration. The final tenth warning is an interface choice.

Add an owner-scoped GET /attempts projection to retrieve the current specification and recover open attempts after process death. Include invalidated and completed history. Keep grading out of the projection. Manual mobile submission sends the latest quoted version. Timeout-only submission delegates to the existing deadline check so a premature client request cannot end an attempt early. Existing submit clients remain compatible. No schema or dependency change.

Keep review flags and pending choices in memory. Reconcile ambiguous saves against the server and never silently replay over a competing edit. Use server-provided terminal results and authorized review only. Keep isolated synthetic mock approvals separate from practice and production. Phase 8F and public release require separate approval.

## D21 — 2026-12-19 · Phase 8F mobile learning analytics

The owner authorized the bilingual progress dashboard only. Keep the [Phase 7 service](architecture/PROGRESS_ENGINE.md) authoritative for all metrics, classifications and study targets. Use its inclusive UTC default and bounded custom ranges. Show separate practice and mock samples, distinguish absent observations from zero accuracy and explain the limits of readiness. Retain the server’s ordering for concept review. Use themed Flutter bars with readable text and semantics. No chart library is required.

Keep authenticated report state in auto-disposed Riverpod providers tied to the active generation. Refresh on confirmed learning events. Pass current curriculum filters in session-bound navigation state and leave existing practice sessions intact. Restrict ungraded recall to the localized practice-only missed projection. Preserve the [evidence contract](architecture/LEARNING_EVIDENCE_CONTRACT.md), immutable mock outcomes, publication controls and all release gates. Phase 8G requires separate scope approval.

## D22 — 2026-12-19 · Phase 8G profile, settings and Canadian guidance

Owner authorization covers the remaining MVP mobile interfaces. Keep the [existing API](API_DOCUMENTATION.md) and reuse the authenticated transport, secure credential storage and learning summary. Limit account editing to the account language and optional Canadian region. Retain separate non-sensitive device preferences across sessions. Use native platform channels for three display settings and browser handoff without additional dependencies.

Use the existing recovery and reset protocol. Revoke listed sessions individually with the current one last, acknowledge partial failure and avoid a claim of atomic global logout. Require fresh proof and affirmative confirmation before deletion. Preserve queued erasure and invalidate local private state after acceptance.

Offer published guidance to guests and members. Keep checklist marks transient and official links subject to confirmation, publication checks and a strict government HTTPS allowlist. Keep all policy drafts visibly marked and defer final terms, support channels and legal approval. Preserve all existing production gates. Phase 8H and release need separate owner authorization.

## D23 — 2026-12-20 · Phase 8H stabilization only

The owner authorized execution, integration testing and defect resolution through Phase 8H and chose installed tools only. Use isolated credentials, disposable databases and the existing editorial controls. Separate backend, Flutter, emulator and physical-device evidence. Native acceptance remains open. Phase 9, new features, production publication and deployment require separate approval.

## D24 — 2026-12-20 · Phase 9A administration foundation

The owner authorized the staff web foundation, authentication, authorization and verification only. Use [React and strict TypeScript](architecture/ADMIN_ARCHITECTURE.md) under admin/ and the existing FastAPI modular monolith. Add a read-only staff permission projection. Preserve current credentials, rotating cookies, MFA, actor checks, database schema and independent publication decisions. Show only known user-scoped data. Defer full staff modules, general provisioning and deployment. Phase 9B requires separate approval. Android physical-device acceptance and iOS validation remain outstanding.

## D25 — 2026-12-20 · Phase 9B learning content management

The owner authorized learning management under existing publication policies. Add a scoped staff index and reuse immutable import, versioned decisions and append-only audit infrastructure. Editing a draft also creates a new revision because database triggers freeze snapshots at creation. Chapter membership follows the pinned topic. Use reviewer withdrawal for archival. Do not delete history or implement an approval dashboard, assessment algorithms or new services. No later phase or public release is authorized.

## D26 — 2026-12-20 · Phase 9C inventories and examination management

Use the existing bilingual question model and immutable editorial revisions. Derive coverage through pinned concepts and preserve the original pool. Keep the reviewed exam baseline in code and store proposals separately. Check eligible mock inventory at submission and block activation. No approval dashboard, bulk import interface, deployment or subsequent phase is authorized.

## D27 — 2026-12-20 · Phase 9D review and publication

Separate approval from publication using the existing reviewer permission and an approved state. Require fresh review for every new revision. Close correction requests as rejected with a retained explanation. Keep the existing shared queue model without assignments. Preserve the independent author boundary and disable proposal activation. Development scope only. Production decisions, deployment and Phase 9E require separate authorization.

## D28 — 2026-12-20 · Phase 9E Canadian legal content

Extend existing immutable source, rule and guide snapshots and reuse Phase 9D review. Use manual evidence references and an on-demand 30-day reverification view. Keep proposed and historical sources outside publication. Preserve legacy records and require complete evidence for new decisions. No active migration, production approval, deployment, personalized legal decision or Phase 9F authorization.

## D29 — 2026-12-20 · Phase 9F draft imports

Use the existing 500-record document ceiling and a 2 MiB per-request cap. Keep bounded synchronous batches based on [isolated measurements](testing/IMPORT_PERFORMANCE_REPORT.md). Store append-only receipts and require explicit confirmation before every multi-record write. Invalidate previews on any editorial audit change or after 15 minutes or UTC midnight. Keep uploads in memory. No production publication, active migration, deployment or Phase 9G authorization.

## D30 — 2026-12-20 · Phase 9G

Separate administrators from auditors and publishers. Restrict reassignment to enrolled non-administrator staff. Protect every administrator target and serialize last-administrator closure checks. Require a ten-minute login window and purpose codes. Keep immutable event records in PostgreSQL. Use bounded UTC reports with a five-learner disclosure threshold and direct SQL based on [measurements](testing/ANALYTICS_PERFORMANCE_REPORT.md). These development defaults require privacy and operational review before release.

## D31 — 2026-12-20 · Phase 9H

Reuse the existing recursive exclusion set with a left join for staff question facets. Its UNION yields unique non-null IDs so absence indicates eligibility. Keep all exact pins, pool boundaries and learner queries. [Bounded measurements](testing/ADMIN_PERFORMANCE_REPORT.md) support this change without caching, schema changes or global database tuning. Keep heartbeat reporting deferred. Phase 10 requires separate approval.
