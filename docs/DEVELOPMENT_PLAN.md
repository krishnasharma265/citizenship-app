# Delivery and validation plan

**Current gate G0 — blueprint review pending.** No feature work, dependencies, scaffolding or migrations authorized. The sequence below applies only after recorded approval of scope and architecture.

| Gate | Proposed work after approval | Exit evidence |
|---|---|---|
| G0 | Owner reviews [requirements](PRODUCT_REQUIREMENTS.md), [architecture](ARCHITECTURE.md), [decisions](DECISIONS.md) and risk ownership. | Record accepted revision, approver, date, conditions, pilot scope and authorized first slice. Resolve blocking deployment and identity assumptions. |
| G1 | Establish Docker build, settings, FastAPI entry, PostgreSQL, Alembic, Pytest and private health probes. | Clean build and migration, invalid configuration fails closed, boundary tests and recovery drill on synthetic data. |
| G2 | Users, authentication, staff provisioning, transactional notifications and deletion. | R2. Session isolation, staff MFA, recovery replay, delivery retry and erasure demonstrated. |
| G3 | Legal content, administration, guidance, lessons and lesson progress. | R1, R3, R7, R8 with synthetic content. Independent publication and withdrawal exercise. Obtain rights and reviewer sign-off before using real materials. |
| G4 | Questions, sample practice, missed items and progress. | R4 and practice portion of R6. No leaked keys, duplicate counts or cross-account reads. |
| G5 | Examinations and history. | R5 and remainder of R6. Verify Canadian format, original question pool, scoring, cutoff and accessible alternatives before enabling mocks. |
| G6 | Pilot readiness, user experience and operations. | R9 and full regression. Review privacy, name, language, security, monitoring, backups, rollback and support. Explicit go-live decision required. |

These gates describe dependency order, not calendar or staffing commitments. Defer pricing, eligibility and advanced services to separate decisions.

## Test strategy

- **Unit** — Pytest parameterized domain cases with injected clock, deterministic selection and fake ports. Include rejected transitions, language mismatch, time boundaries and insufficient pools. Keep research examples outside executable rule fixtures.
- **Integration** — disposable PostgreSQL in Docker using real Alembic migrations. Exercise constraints, transaction rollback, connection limits and competing sessions. Race answer saves with submission, withdrawal with publication and lease expiry with delivery acknowledgements. Assert one score and observation. Test populated upgrades and safe rollback paths.
- **Contract and API** — validate generated OpenAPI, authorization matrix, safe error bodies, cursor limits, duplicate requests, stale ETags and template redaction. Test email adapter through a controlled fake and provider sandbox. Verify later adapters against common contracts.
- **Architecture** — fail CI for import cycles, external dependencies in domain code, non-owner repository imports or unapproved module edges. Review migration ownership and raw SQL separately.
- **System** — exercise guest to verified learner, interrupted practice, resume on another device, correction and withdrawal, deletion and restore. Include keyboard and screen reader testing, narrow displays and localization checks. Use synthetic content and accounts.
- **Operational** — define peak concurrency, latency and error budgets, recovery point and recovery time targets with owner before load tests. Test slow provider, exhausted pool, database restart and worker crash. Record observed results and remediation.

Every pull request requires review, tests and dependency checks. For release, build one immutable image, test it against a staging database, take a recovery point, run a single compatible migration job, roll out API and workers, check readiness and run smoke tests. Roll back to a compatible image on regression. Prefer forward repair for incompatible data changes. Rehearse emergency content withdrawal independently of software deployments.

## Production evidence gate

Assign a qualified reviewer and backup. For each Canadian source record URL, precise locator, scope, effective dates where relevant, verification timestamp, review due date and permission decision. Verify exam format separately from question licensing. Distinguish publisher claims and historical guidance from approved material. Block unreviewed releases. No individual eligibility logic is included in this plan.
