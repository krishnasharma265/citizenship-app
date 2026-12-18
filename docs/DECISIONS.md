# Decision register

2026-12-18 · [Architecture](ARCHITECTURE.md) · [Progress](PROGRESS.md)

| ID | Status | Decision and consequences |
|---|---|---|
| D01 | Owner confirmed | Canada exclusively. Stop broad market research. Preserve previous country research as context. No international routing or country abstractions. |
| D02 | Owner direction, design pending review | Feature-first modular monolith with Clean Architecture. In-process calls and one release simplify consistency. Independent scaling and fault isolation are limited. |
| D03 | Proposed initial stack | Python for domain policies and tests, FastAPI for typed HTTP contracts, PostgreSQL for constraints and transactions, SQLAlchemy for mappings and unit of work, Alembic for ordered upgrades, Pydantic Settings for startup validation, Docker for repeatable environments and Pytest for layered verification. Pin supported versions after review. |
| D04 | Proposal | Free adult study pilot, same-origin browser and English first. Smaller initial scope leaves French launch, native mobile and offline synchronization unresolved. |
| D05 | Proposal | Synchronous data access, atomic progress and a PostgreSQL-backed delivery worker avoid extra services. Monitor lock waits, retries and polling overhead. |
| D06 | Required safeguard | Research is evidence awaiting review. No unverified rule may drive eligibility. No MVP assessment, payments or advanced AI integration. |
| D07 | Required gate | Product and architecture approval must precede implementation. G0 is open. |

## Decisions still needed

| When | Decision owner and issue |
|---|---|
| Before implementation | Product owner approves scope, audience, languages, free access, browser assumptions and first slice. Engineering reviews stack versions, identity approach, MFA, email provider, hosting and operational capacity. |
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
