# CitizenPath project progress

**Current status** — Canada only. Architecture approved. Phase 4 content foundation implemented. Public release and further phases remain unapproved. Earlier entries describe historical status.

## 2026-12-18

**Initial legal research completed. Detailed legal verification pending.**

The six documents in [research/legal/](research/legal/) form the accepted baseline.

- The primary references are [Canada](research/legal/CANADA.md), the [UK](research/legal/UK.md) and the [US](research/legal/USA.md). The [country comparison](research/legal/COUNTRY_COMPARISON.md) summarizes them.
- [SOURCES.md](research/legal/SOURCES.md) centralizes legal evidence. [RESEARCH_GAPS.md](research/legal/RESEARCH_GAPS.md) tracks all outstanding verification requirements.
- The [previous ChatGPT research](archive/INITIAL_LEGAL_RESEARCH.md) is preserved for historical reference only.

Many effective dates and regulatory references remain unresolved, and most sources were reviewed through extracts. No unverified legal rule may determine eligibility conclusively.

The project remains in research and product discovery. Application implementation has not started.

## 2026-12-18 — Competitor discovery

Completed the initial public comparison for [Canada](research/competitors/CANADA_COMPETITORS.md), the [UK](research/competitors/UK_COMPETITORS.md) and the [US](research/competitors/USA_COMPETITORS.md). The [original baseline](research/competitors/COMPETITOR_RESEARCH.md) remains intact. The [feature comparison](research/competitors/FEATURE_COMPARISON.md) covers 31 distinct offerings across 33 country entries.

The [pricing review](research/competitors/PRICING_COMPARISON.md) found no verified product revenue. The [review sample](research/competitors/CUSTOMER_PAIN_POINTS.md) includes 32 reports, 20 since July 2026. [Market gaps](research/competitors/MARKET_GAPS.md) include a potential naming conflict with an existing US provider. See [sources](research/competitors/SOURCES.md) and [verification gaps](research/competitors/RESEARCH_GAPS.md).

Local checkout, hands-on testing, broader customer research, legal verification and commercial validation remain pending. No country selected or application implementation started.

## 2026-12-18 — Canada-only blueprint

The owner finalized Canada as the exclusive market. Broad market research stopped. [Decisions](DECISIONS.md) distinguishes confirmed direction from assumptions and open choices.

- [MVP requirements](PRODUCT_REQUIREMENTS.md) and [architecture](ARCHITECTURE.md)
- [Proposed folders](architecture/FOLDER_STRUCTURE.md), [module responsibilities](architecture/MODULE_RESPONSIBILITIES.md) and [system flows](architecture/SYSTEM_FLOWS.md)
- [Database](DATABASE_DESIGN.md), [API](API_DOCUMENTATION.md), [security](SECURITY.md) and [development plan](DEVELOPMENT_PLAN.md)

Initial research preserved. Canadian legal verification, licensing, branding and pilot readiness remain open. No features, scaffolding or runtime dependencies added. Next gate is recorded owner review and approval before implementation.

## 2026-12-18 — Phase 1 foundation complete

The owner approved the architecture and authorized the foundation only. Implemented the src package, settings, app factory, lifespan, safe logging and error handling, liveness, Docker Compose, tests and CI definition. See [startup](../README.md), [decisions](DECISIONS.md) and [test report](TEST_REPORT.md). Local and Docker HTTP probes passed. Eleven tests passed with one dependency warning. Hosted CI remains unverified.

Phase 2 has not started. Confirm its scope, database version, migration and credential ownership, local and CI isolation, readiness criteria and recovery expectations before authorizing persistence work.

## 2026-12-18 — Phase 2 database infrastructure

Reverified Phase 1 before editing. Added async PostgreSQL infrastructure, scoped transactions, readiness, Alembic, local Compose storage and isolated CI and integration databases. [Verification evidence](TEST_REPORT.md) includes 22 passing tests, quality checks and an outage and recovery exercise. No business mappings or revision scripts exist.

Before Phase 3 confirm the authorized slice, first feature schema and privacy requirements, migration ownership, least-privilege roles, transport security and recovery targets. No account or identity implementation started.

## 2026-12-18 — Phase 3 identity backend

Implemented user profiles, authentication and transactional notifications with one module-owned schema revision, shared application image and separate delivery and erasure worker. [API](API_DOCUMENTATION.md), [D11](DECISIONS.md), [schema](DATABASE_DESIGN.md), [operator instructions](../README.md), [security gates](SECURITY.md) and [test report](TEST_REPORT.md) updated.

All 28 tests passed locally with one inherited warning. Compose verification used synthetic accounts. The request ended at the persistence-model requirement. Remaining production work includes mail and frontend configuration, staff enrollment and recovery, capacity and key management review. No further phase started.

## 2026-12-18 — Phase 4 Canadian content foundation

Completed bilingual content revision storage, source resolution, learning hierarchy, question selection, general guidance, editorial controls and JSON imports. Existing Canadian legal research remains unchanged. The [development bundle](../backend/content/canada.demo.json) contains ten draft examples and no approved materials. See the [authoring guide](CONTENT_AUTHORING_GUIDE.md), [model](architecture/CONTENT_MODEL.md), [decisions](DECISIONS.md) and [verification](TEST_REPORT.md).

All 46 local tests passed with one inherited warning. No examination attempts, scoring, learner progress, eligibility assessment, monetization or advanced integrations were added. Before Phase 5 obtain owner scope approval, verify exam format and rights, review both languages, provision independent staff and ensure adequate separate question pools. Validate operational limits before public release.
