# CitizenPath project progress

**2026-12-20 · Canada only · Phase 9H administration stabilization verified in isolation.** Phase 8H.2 Android physical-device testing and iOS verification remain open.

## Completed implementation and recorded results

Each backend row gives the final local suite for that phase, including earlier tests. Counts are cumulative. See the [test report](TEST_REPORT.md) for commands and limitations.

| Phase | Delivered | Pytest | Other recorded evidence |
|---|---|---|---|
| 1 · Foundation | FastAPI factory, settings, logging, error handling, liveness, Docker and CI configuration | 11 passed in 0.20 s | Local and container liveness verified |
| 2 · Persistence | Async PostgreSQL, scoped transactions, Alembic and readiness | 22 passed in 0.59 s | Database outage returned readiness 503 and liveness 200. Readiness recovered to 200 |
| 3 · Identity | Profiles, authentication, session revocation, recovery, account erasure and transactional email | 28 passed in 3.87 s | Compose exercised synthetic accounts and worker deletion |
| 4 · Canadian content | Bilingual revisions, sources, learning hierarchy, question pools, guidance, editorial controls and imports | 46 passed in 5.29 s, zero skipped | Ruff lint and format passed across 58 files. Strict Mypy passed on 57 source files |
| 5 · Practice | Filtered bilingual sessions, guest feedback, authenticated history and atomic observations | 53 passed in 35.76 s, zero skipped | PostgreSQL 17 migration round trip and drift check passed. Ruff checked 66 files and strict Mypy checked 65 |
| 6 · Mock examinations | Authenticated timed attempts, recovery, grading, review and atomic mock evidence | 59 passed in 49.25 s, zero skipped | Migration round trip and drift check passed. Ruff checked 73 files and strict Mypy checked 72 |
| 7 · Progress | Lesson completion, analytics, missed practice questions and educational readiness | 68 passed in 59.47 s, zero skipped | Migration round trip passed. Ruff checked 79 files and strict Mypy checked 78 |

Ruff and Mypy passed in each phase. Each suite recorded one Starlette TestClient warning about deprecated httpx integration. Phase 4 added 18 cases. Alembic upgraded, rolled back to `39be6d18f7f2` on disposable PostgreSQL and upgraded again with no detected drift. Compose applied both revisions from scratch. A dry run wrote nothing, import created ten drafts and ten audit entries, and replay changed nothing. Public reads exposed no drafts.

Public practice prompts exclude answers. Mock selection requires an authenticated attempt. Practice grades one turn at a time. Learner workflows beyond the Phase 8G mobile interfaces, mastery, residency and eligibility remain deferred. Payments and advanced learning integrations remain deferred. See the [decision register](DECISIONS.md) and [content model](architecture/CONTENT_MODEL.md).

## Phase 8A foundation record

Implemented the [Flutter foundation](../mobile/README.md), English and French shell, theme controls, reusable components, secure storage abstraction, five destinations and manual development liveness diagnostic. All 13 mobile tests passed separately from the 68 previously recorded backend tests. Flutter analysis and formatting passed. The real Dart client reached the backend over loopback. See [test details](TEST_REPORT.md), [English preview](screenshots/home-en.png) and [French preview](screenshots/home-fr-dark.png).

Android and iOS have not been built or run. The temporary SDK does not establish a permanent workstation setup. No business screens, login workflow, backend changes or publication are included.

## Phase 8H prerequisites

1. Phase 8H stabilization authorized under D23. Preserve evidence identity, account erasure, timing, atomicity and content safety tests. The [development plan](DEVELOPMENT_PLAN.md) is a planning reference.
2. Recheck [B4 and B](research/legal/SOURCES.md) before changing the mock specification. Retain previous snapshots. Record unresolved evidence in the [legal gaps register](research/legal/RESEARCH_GAPS.md). Unverified rules cannot determine eligibility.
3. Before using real content, confirm rights and source currency, provision independent reviewers with MFA and review English and French together under the [authoring guide](CONTENT_AUTHORING_GUIDE.md). For exam delivery, confirm sufficient approved original questions in each separate practice and mock pool.

4. Provision the Android SDK, compatible JDK and an emulator or device. Arrange macOS and Xcode for iOS. Confirm native identifiers, signing, storage behaviour and accessibility.
5. Review the shell and bilingual wording. Validate [native authentication](MOBILE_AUTHENTICATION.md) against the chosen HTTPS origin and mailbox, including process death, rotation, revocation and offline logout.

## Outstanding release work

- Validate production SMTP and browser verification/reset flows, staff provisioning and recovery, key rotation and editorial access controls. Complete the [security review](SECURITY.md).
- Verify hosted CI, browser rendering, database role separation, TLS, backup restoration and capacity under load, including pool sizing and editorial contention. Track the TestClient warning during dependency maintenance.
- Resolve pilot audience and access, accessibility, French UI coverage, privacy, retention, data location, incident ownership and [potential name confusion](research/competitors/MARKET_GAPS.md). Local verification used synthetic clearance metadata and provides no production licensing approval.

## Historical record

The entries below preserve the scope and approvals at each milestone.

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

## 2026-12-18 — Phase 5 practice engine

Implemented filtered, randomized English and French sessions with pinned revisions, shuffled options, continuation, automatic completion, authorized feedback and protected history. Signed-in submissions and progress observations commit together. Guest state expires without learner history. Source withdrawal and expiry block feedback, including replay. See [D13](DECISIONS.md), the [practice API](API_DOCUMENTATION.md#phase-5-practice) and [test evidence](TEST_REPORT.md).

The isolated PostgreSQL run used synthetic approvals through existing publication controls. Real inventory, translations and rights remain unverified. Before release, measure selection cost, contention, throttle behaviour and cleanup lag. Phase 6 has not started.

## 2026-12-18 — Phase 6 mock examination engine

Completed the independent [mock examination backend](architecture/EXAMINATION_ENGINE.md). IRCC study and online testing pages verified for specification revision 1. Authenticated learners can create, resume, modify and submit bilingual attempts. An overdue sweep shares the same atomic grading and progress path. The deadline remains binding even during disconnection or worker downtime. Unsafe pins invalidate ungraded attempts. Withdrawal suppresses historical feedback.

The [test report](TEST_REPORT.md) records the isolated PostgreSQL run. There is no approved production inventory. Source rights, editorial and translation review, security assessment, accessible browser flows, performance measurements, worker outage drills and deployment validation remain open. Phase 7 has not started.

## 2026-12-18 — Phase 7 learning analytics

Implemented authenticated progress APIs, exact-revision lesson completion, historical hierarchy mapping, separate practice and mock measures, activity, streaks, trends, observed weak areas, readiness reasons and current missed practice prompts. [D15](DECISIONS.md), [engine](architecture/PROGRESS_ENGINE.md), [evidence contract](architecture/LEARNING_EVIDENCE_CONTRACT.md) and [local test evidence](TEST_REPORT.md) document the decisions.

All 68 tests passed with one existing warning. Production content clearance, bilingual review, security, privacy, performance, accessibility and operational validation remain pending. Review the heuristic thresholds, reporting windows and display language with the product owner. Phase 8 has not started.

## 2026-12-18 — Phase 8A mobile foundation

Implemented [D16](DECISIONS.md) under mobile/. The Flutter project includes Android and iOS hosts and standalone widget renders. Native validation, manual accessibility review and existing production gates remain pending. Phase 8B followed under D17.

## 2026-12-19 — Phase 8B learner authentication

Implemented [D17](DECISIONS.md) and [native authentication](MOBILE_AUTHENTICATION.md) for the bilingual learner client. Welcome, language choice, registration, resend, verification, recovery, reset, protected navigation, secure restoration, shared refresh and logout are implemented. Existing shell destinations require a live session at entry. App identifiers remain provisional.

[Automated checks](TEST_REPORT.md) passed with 22 Flutter tests, 18 targeted backend tests and a local Dart-to-FastAPI authentication smoke. Android and iOS device verification remains outstanding. Phase 8C followed under D18.

## 2026-12-19 — Phase 8C home and learning

Implemented [D18](DECISIONS.md) in the [mobile client](../mobile/README.md). The bilingual dashboard reports current lesson progress, chapter summaries, streaks, recent activity and observed weak areas. Authenticated and guest readers can browse the published hierarchy and read sourced lessons. Only authenticated learners can complete a revision. No backend, database, dependency, release or content changes.

[Automated evidence](TEST_REPORT.md) includes 31 Flutter tests, one preview run and 27 backend regressions. Android SDK and native device validation remain outstanding. Cross-device bookmarks and individual lesson checkmarks need a future server contract. Before Phase 8D, confirm scope, guest rules and question inventory requirements for any proposed practice or mock work. All release gates remain open. Phase 8D followed under D19.

## 2026-12-19 — Phase 8D practice

Implemented [D19](DECISIONS.md) and the [practice flow](../mobile/README.md). Signed-in and guest learners can select scope, difficulty and length, answer multiple-choice and true/false prompts, review server feedback with citations and finish a session. Account history supports continuation. Practice observations update existing progress reports. The mock interface remains deferred.

Six synthetic bilingual practice questions were generated, submitted and approved in disposable testing databases only. Non-testing catalogues reject the reserved inventory. No production content, credentials, new dependency, schema change or deployment was introduced.

[Verification](TEST_REPORT.md) passed with 42 Flutter tests, 41 targeted backend tests and a live localhost Dart transport exercise. Android SDK, native accessibility and physical-device verification remain outstanding. Before Phase 8E obtain scope approval, confirm examination specifications and evidence if applicable, preserve separate approved inventory and complete target-device setup. Production licensing, source verification, bilingual review, security, privacy, operational and release gates remain open. Phase 8E followed under D20.

## 2026-12-19 — Phase 8E mobile mock examinations

Implemented [D20](DECISIONS.md) and the [mobile exam flow](../mobile/README.md#timed-mock-exams). The interface covers bilingual instructions and language selection, creation, timed navigation, flagged review, versioned answer changes, submission confirmation, expiry, history, recovery, results and permitted explanations. The backend provides the owner-only overview and checks optional submission preconditions. No new assessment rules, schema, dependencies or full progress dashboard.

[Verification](TEST_REPORT.md) passed with 54 Flutter tests, 31 targeted backend tests and a live loopback Dart transport exercise. Isolated test content went through separate editorial identities. No production content was approved. Native device testing, background and process-death behaviour on real hardware, independent licensing and bilingual review, production worker monitoring, privacy, capacity and release gates remain open. Obtain Phase 8F scope and acceptance criteria before further feature work. Phase 8F followed under D21.

## 2026-12-19 — Phase 8F mobile learning analytics

Verified the Phase 8E handoff and retained its lifecycle and evidence regressions. Signed-in learners can review current lesson completion, chapters, topics, concepts, practice and mock outcomes, readiness reasons, weak areas, streaks, active days and weekly trends. EN/FR screens support UTC filtering, current-area practice setup and ungraded missed practice recall. Reports refresh after confirmed activity and are scoped to the signed-in session.

[Verification](TEST_REPORT.md) passed with 62 Flutter tests, 15 targeted backend tests and one live local repository exercise. Native builds, device accessibility, independent bilingual and content review, operational capacity, privacy and production release remain open. Before Phase 8G confirm scope and acceptance criteria, prepare device tooling, validate large report windows and retain all existing release gates. Phase 8G followed under D22.

## 2026-12-19 — Phase 8G profile, settings and citizenship guidance

Verified the Phase 8F handoff. Delivered bilingual account editing, a learning summary, persistent device display settings, active session controls, recovery and confirmed account deletion. Public roadmap and detail screens use the existing publication-filtered guidance and reference contracts. Added temporary checklists, confirmed external links, help, independence and educational notices, and visibly draft privacy and terms information. No backend, dependency, production content or publication changes.

[Verification](TEST_REPORT.md) recorded 77 Flutter tests and a separate live disposable-account exercise. The mock and progress regression suites remain included. D23 subsequently authorized Phase 8H stabilization. Prepare Android and iOS build environments, exercise real storage and external navigation, verify deletion and email operations, and arrange independent bilingual, editorial, support, accessibility, privacy and legal review. Existing security, capacity, evidence and release gates remain open.

## 2026-12-20 — Phase 8H stabilization

Added a bilingual editorial and learner-history regression. All 72 backend tests passed. Verified live probes, database outage and recovery. The installed-tools constraint blocked Flutter, Android and iOS execution. See [remaining acceptance work](testing/RELEASE_READINESS.md). No Phase 9 work started.

## 2026-12-20 — Phase 8H.1 toolchain recovery

Restored the exact Flutter and Dart versions, configured persistent user-local SDK paths, resolved locked dependencies and generated a verified debug APK. Analysis passed and all 77 Flutter tests passed. The isolated PostgreSQL cluster, loopback API and worker were running at handoff. The [device report](testing/DEVICE_TEST_REPORT.md#physical-android-handoff) covers USB reverse, startup and shutdown. No Android device was connected. The earlier missing-toolchain blocker is resolved for Android builds. Native acceptance, all production gates and Phase 9 authorization remain open.

## 2026-12-20 — Phase 9A administration foundation

Implemented [D24](DECISIONS.md). The [staff client](../admin/README.md) provides MFA login, cookie restoration, role-aware routing, an overview and a personal sessions table. Added one staff-context endpoint and isolated development provisioning. [Verification](TEST_REPORT.md) passed 73 backend cases, four frontend unit cases and five real Chrome integration cases. No schema or mobile changes in this phase. No public deployment.

Phase 9B subsequently authorized learning management under D25. Keep the physical Android and iOS checks, independent publication controls, content rights, licensing, privacy, legal, accessibility and operational release gates open.

## 2026-12-20 — Phase 9B learning management

Delivered [bilingual authoring](../admin/README.md#learning-content) for chapters, topics, concepts and lessons, immutable revision history, review submission, reviewer withdrawal and correlated audit records. Apply migration d89ad423c712 before starting updated backend instances. No mobile changes or public deployment. Phase 8H.2 physical Android testing and iOS verification remain outstanding. All legal, editorial, evidence and security gates remain in force.

## 2026-12-20 — Phase 9C question and examination management

Implemented [question inventories and exam proposals](architecture/ADMIN_QUESTION_MANAGEMENT.md). Verified the Phase 9B learning workflow in Chrome and rehearsed both migrations on disposable PostgreSQL. The active mobile database remains at 9ec0039a5560 pending backup and approval. Revision 1 remains active. Phase 9D requires separate approval and reviewer workflow criteria. All existing publication, licensing, legal, privacy, security, device and operational gates remain open.

## 2026-12-20 — Phase 9D editorial review

Implemented [review and publication](architecture/EDITORIAL_WORKFLOW.md) with bilingual comparison, evidence inspection, comments, corrections, independent approval, separate publication, supersession and reasoned withdrawal. Tested migration ae9d20fe2310 on isolated PostgreSQL. The active database remains untouched. No production material approved or deployed. Phase 9E requires separate scope and approval. All outstanding product release gates remain.

## 2026-12-20 — Phase 9E legal content and official sources

Implemented [Canadian source, requirement and guidance administration](architecture/LEGAL_CONTENT_MANAGEMENT.md), licensing and verification references, deadlines, exact revision histories and dependency impact. Existing review, withdrawal and learner validity policies remain. No database migration or research import. No active database changes or production approval. All legal, privacy, licensing, security, device and operational release gates remain open. Phase 9F awaits explicit scope and authorization.

## 2026-12-20 — Phase 9F bulk content import and validation

Delivered [draft-only imports](architecture/BULK_IMPORT_ARCHITECTURE.md), [versioned examples](architecture/IMPORT_SCHEMA_REFERENCE.md), preview and confirmation, duplicate policies, scoped receipts and [isolated performance measurements](testing/IMPORT_PERFORMANCE_REPORT.md). Migration b9f14ec31501 was applied only to disposable databases. Existing legal, editorial, licensing, privacy, security, operational and device gates remain open. No production deployment or Phase 9G work.

## Phase 9G · 2026-12-20

Verified the Phase 9F migration baseline and reran import regressions. Added Users, Analytics, operational summaries and Audit with bounded CSV downloads. See [tests](TEST_REPORT.md) and [account controls](architecture/ADMIN_USER_MANAGEMENT.md). Only disposable databases migrated. Legacy registration dates and worker heartbeat remain unavailable.

Phase 9H requires an explicit scope and approval. Carry forward active migration approval, backup and restore rehearsal, production access and retention review, device verification, security, privacy, licensing, legal, editorial, examination and deployment gates. No specification activation, publication approval or deployment.

## Phase 9H · 2026-12-20

The owner authorized Phase 9H after Phase 9G. Verified administration, API and Flutter host integration. Resolved a slow inventory query and test environment interference. No confirmed outstanding critical or high administration defects. See [integration results](testing/ADMIN_INTEGRATION_REPORT.md). Production remains blocked by the [consolidated checklist](testing/PRODUCTION_READINESS_CHECKLIST.md). Phase 10 has not started.
