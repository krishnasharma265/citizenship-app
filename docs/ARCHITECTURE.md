# Canadian backend architecture

**Proposed modular monolith · review pending** · [Requirements](PRODUCT_REQUIREMENTS.md) · [Decisions](DECISIONS.md)

One repository, one versioned Docker image and one PostgreSQL database. One FastAPI deployment hosts the feature modules. Run Alembic once per release as a separate command. Run the same image in worker mode for durable duties such as email delivery, exam expiry and deletion. A worker shares the release lifecycle. There is no network protocol between business modules.

```mermaid
flowchart LR
  B[Browser] -->|HTTPS| A[FastAPI boundary]
  A --> U[Feature use cases]
  W[Worker command] --> U
  U --> D[Domain policies]
  U --> P[Owned ports]
  X[SQLAlchemy adapters] -. implements .-> P
  Y[Email adapter] -. implements .-> P
  X --> DB[(PostgreSQL)]
  Y --> E[Email provider]
  M[Alembic release command] --> DB
  C[Composition root and settings] -. wires .-> A
  C -. wires .-> W
```

## Dependency rules

- Python packages follow [feature ownership](architecture/FOLDER_STRUCTURE.md). FastAPI validates transport models and delegates. Application handlers enforce authorization, load resources, invoke pure domain policies and control the unit of work. Domain code uses Python values and has no framework, database, configuration or network imports.
- Each consumer owns the interface it needs. At composition time a small adapter maps requests to the supplying feature's public commands or queries. Exchange immutable IDs, revisions and value snapshots. Never pass sessions, ORM objects or provider payloads across feature APIs. [Allowed calls](architecture/MODULE_RESPONSIBILITIES.md) are directional.
- SQLAlchemy repositories map rows to domain values. Start with synchronous sessions and synchronous FastAPI handlers for blocking work. Use bounded connection pools and timeouts. Budget the sum of replicas × processes × pool ceilings, workers and maintenance connections below the database limit. Profile before adding async complexity.
- The entry use case owns one transaction. Participating feature adapters use transaction-scoped repository bindings created by the root. Only the outer unit commits. A failure rolls back all local effects. No provider call inside a transaction. Read committed plus row locks, optimistic versions and unique constraints protect conflicting writes. See [persistence](DATABASE_DESIGN.md).
- Queries use an owning feature's published read interface. Compose dashboard results in application code. Add projections only for measured read pressure. Notifications never participate in scoring. Durable delivery details are in [flows](architecture/SYSTEM_FLOWS.md).

## Configuration and operations

Pydantic Settings reads validated runtime values once per process at startup. Inject only the typed subset each adapter needs. Keep nonsecret defaults in source, local secrets in ignored developer settings, production secrets in deployment-mounted secret files or protected environment variables. Use one documented precedence order, reject duplicated sensitive values and forbid local files in production.

| Group | Required behavior |
|---|---|
| Runtime | Validate environment, trusted hosts, public origin, log level and request limits. Reject debug or wildcard credentialed origins in production. |
| Storage | Runtime database credentials, connection and statement timeouts, pool limits. Only release command receives migration credentials. |
| Identity | Session and token lifetimes, key identifiers, origin checks and recovery limits. Missing key or invalid lifetime fails startup. |
| Delivery | Enable only with sender identity, provider credential, retry ceiling and lease duration. Invalid enabled configuration blocks startup. |

Operational settings must never override legal evidence, exam specifications or publishing permissions. Use structured logs with correlation IDs, route templates, timings and safe error codes. Monitor latency, errors, saturation, overdue reviews, job age, terminal failures and restore readiness. Separate liveness from readiness. Drain requests on shutdown and let abandoned leases expire. Set service targets before pilot load tests.

## Background processing boundary

Each domain owner exposes bounded claim and execute operations. The worker entry point schedules due notifications, examination deadline sweeps and erasure checkpoints. Use PostgreSQL as the source of work. Reclaim overdue items on restart. Separate per-duty limits prevent an email backlog from starving deadline processing. Record attempt counts, failure class and next retry, with operator replay through audited procedures. FastAPI in-process callbacks must not be the only record of required work.

## Extension decisions

| Later capability | Seam and constraints |
|---|---|
| Adaptive learning and Knowledge Space Theory | Learning initially orders lessons explicitly. Later inject a selection policy over versioned concept IDs, prerequisite relationships and progress observations. Validate graph cycles, model versions, sparse history and deterministic fallback. Do not change mock scoring. |
| Recommendations | A future ranker can consume consented progress summaries through a query or committed events. Return eligible content IDs with reasons. Recheck publication on read. Keep chronological study available. |
| LLM, retrieval and pgvector | A future tutoring use case owns generation and retrieval ports. Index only approved, licensed revisions via a rebuildable projection keyed by revision, chunk, locale and embedding model. Add pgvector through a measured migration only then. Filter before retrieval and recheck after retrieval. Withdrawals invalidate derived data. Require source support or abstain. No legal determinations, private histories or write authority. |
| Payments | Payments owns checkout, event verification and reconciliation ports. A provider adapter maps external IDs and events to internal states. Access checks consume entitlements. Each provider must pass the same replay, refund and settlement tests. |

These are design seams only. No SDKs, vector extensions, broker, distributed cache, general plugin system or speculative interfaces in the initial build. A shared database reduces deployment overhead and supports atomic writes but demands import tests and ownership discipline. Reconsider extraction only for demonstrated isolation, scaling or team needs.

[API](API_DOCUMENTATION.md) · [Security](SECURITY.md) · [Delivery](DEVELOPMENT_PLAN.md)
