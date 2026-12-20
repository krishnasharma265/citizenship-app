# Security and privacy review plan

Proposed controls, no deployment or compliance certification. [API boundary](API_DOCUMENTATION.md) · [Data model](DATABASE_DESIGN.md)

## Trust and data

Treat browsers, email links, staff input, uploaded content and external callbacks as untrusted. Only the API and authorized worker access private PostgreSQL. Use synthetic nonproduction records. Public content, private learning history, restricted credentials and privileged audit data have separate access policies. Do not collect passport numbers, immigration files, travel histories, addresses or payment details in the MVP. Optional region supports learning only.

| Threat | Control | Required negative test |
|---|---|---|
| Credential guessing and enumeration | Reviewed Argon2id password implementation with calibrated cost, generic acknowledgements, per-account and network throttles with shared enforcement across replicas. Staff require MFA and controlled recovery. | Attempts across two replicas hit the same budget. Replay of an already used factor or reset token fails. |
| Session theft, fixation and CSRF | Opaque random session IDs stored as digests. Secure, HttpOnly, host-only SameSite cookies. Rotate on login and privilege change. Enforce idle and absolute expiry, revocation, CSRF tokens and exact allowed origin. | Cross-site requests, expired tokens and pre-login session reuse fail. |
| Access to another learner or answer keys | Derive owner from actor context. Authorize every object and list. Separate response models and assessment pools. No client scores, deadlines or privilege fields. | Substitute IDs and choice IDs, inspect active responses, inject a score and call admin routes as learner. |
| Unsafe publication | Explicit editor, reviewer, auditor and withdrawal capabilities, independent approval, immutable revisions, sanitized plain text or allowlisted markup and approved HTTPS source domains. No arbitrary URL fetching. | Block self-approval, script injection, expired rights and revoked citations in active and historic views. |
| Token and secret disclosure | TLS, encrypted storage and backups, restricted secret injection, key IDs and rotation. Hash tokens. Encrypt short-lived delivery envelopes with keys separate from the database. | Scan structured logs, job failures and recovery traces for raw credentials, email, answer text, tokens and cookies. |
| Abuse and resource exhaustion | Body, query and batch limits, SQL bind parameters, bounded pools and timeouts. Deny unnecessary cross-origin access and configure security headers. | Reject excessive pagination and malformed inputs. Recover after provider timeout and expired lease. |

Use distinct non-owner database roles for migrations, runtime and operational access. Scope worker access to required duties. Isolate production secrets from builds. Use non-root Docker processes, pinned reviewed dependencies and base images, vulnerability scanning and reproducible builds. Disable public debug traces. Document staff enrollment, emergency access, MFA reset and privilege revocation before activation.

## Lifecycle and incidents

Approve a retention schedule by data class before collecting real data. Include session expiry, logs, content attribution, audit, backups, deletion receipts and support requests. Implement access and correction procedures, immediate account suspension on deletion request, retryable erasure and verification after restore. Never retain raw recovery envelopes past consumption or expiry. Record minimal audit metadata with restricted access. Alert on staff grant changes, repeated login failures, withdrawn content exposure and stalled deletion.

Assign incident lead, escalation contacts and restoration authority. Rehearse session or key compromise, harmful publication and database loss. Contain by revoking credentials or withdrawing content, preserve minimized evidence, assess notification duties with qualified counsel, restore from validated backups, reconcile deletions and review corrective actions. Obtain privacy review of Canadian federal and provincial applicability, hosting regions, subprocessors, accessibility and language obligations. No legal conclusion is assumed.

## Future gates

Before introducing calculation histories, assess necessity and consent and prefer transient computation. For payment callbacks verify signed raw bytes, freshness and replay IDs before state changes. Use hosted payment entry. For AI, evaluate prompt injection, source poisoning, citation accuracy, model retention and unsafe advice with release-blocking tests. Never expose credentials, personal timelines or write capabilities to a model.

## Phase 3 implementation and remaining gates

Argon2id uses 64 MiB, three iterations, parallelism two and up to four simultaneous hash operations per application instance. Benchmark under deployment limits. Passwords are 12–256 characters at enrollment and reset. The server lowercases email and rejects unknown write fields. Registration and recovery acknowledge valid requests generically. PostgreSQL throttling persists independently of the identity transaction, with 100 network and 12 identity attempts per ten-minute window where applied. Confirm proxy trust, ingress limits, enumeration timing and shared-network impact before release.

Use a random JWT signing secret of at least 32 bytes and an independent Fernet key. HS256 is fixed and required claims include issuer, audience, expiry, issue time, purpose, user, token and session IDs. Defaults are ten minutes access, seven days since refresh and thirty days absolute. HS256 verifiers can mint tokens. Restrict keys to trusted processes. Plan key rotation and recovery before deployment. Rotating the envelope key without migration can invalidate pending mail and enrolled factors.

Opaque secrets use random bytes and SHA-256 lookup digests. Verification lasts one day and reset thirty minutes. Pending recovery requires choosing a new password. Links contain fragment credentials, and require explicit submission. The server cannot recall already delivered email. Encrypted outbox payloads are cleared on completion, terminal failure, expiry or cancellation. The worker periodically removes expired rows and delivery metadata seven days after expiry. Development mailbox files are separate encrypted delivery copies. Discard after testing.

Retries use exponential backoff and jitter with five claims maximum, two-minute leases and stable message IDs. Monitor delivery_failed and worker_cycle_failed. Add alert routing, key rotation drills, pending-account retention, independent review, controlled staff TOTP provisioning and tested staff recovery before public use. No real SMTP mailbox or production TLS deployment was tested.

Security design references include [OWASP password storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) and [RFC 9700 refresh token protection](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14).

## Phase 4 publication controls

Separate editor, reviewer and auditor capabilities reuse the authenticated staff and MFA boundary. Authors cannot approve their own work even if their role changes. Withdrawal uses reviewer authorization. Restrict staff JWTs and editorial snapshots as answer-key material. An editor's submitted metadata is an attestation to be checked by the reviewer. The system does not independently prove licensing, official accuracy or translation equivalence.

Public selection uses allowlisted fields and opaque option identifiers. Learners cannot choose the mock pool. Keep mock material out of public data exports, search indexes, logs and future model context. Review prose and option ordering for accidental clues. Only scoped practice feedback and finalized examination review expose authorized answers.

Render content as text. The service validates specific HTTPS government hosts without making requests to supplied URLs. Check URLs and redirects manually at review. Set ingestion size and rate limits at the deployment edge. Protect database DDL and trigger ownership separately from runtime access. Exercise emergency source withdrawal before release. Treat staff UUIDs and audit metadata as restricted information.

## Phase 5 practice controls

Treat X-Practice-Token as a bearer secret. Redact it, cookies, authorization, idempotency keys and response bodies at every proxy. Use TLS and no-store. Guest credentials have 256 random bits. The database stores only a token digest and a keyed choice proof for replay, with no guest outcome, account or observation. Check expiry on access. The worker prunes expired sessions on its five-minute maintenance cycle. Monitor cleanup lag and restrict database backups.

Practice session, answer and history traffic shares a separate PostgreSQL bucket of 240 requests per client address per ten minutes. Configure trusted proxy forwarding and tune shared-network limits before release. Rate limits reduce automated collection but legitimate feedback can still be copied. Restrict request sizes at the edge.

Authorization precedes turn lookup. Only the current turn accepts a new answer. Session locks serialize races. Invalid, withdrawn, expired or superseded pins fail closed on retrieval and grading, including retries. Prior outcome metadata remains until account erasure. No feedback is cached. Test dependency withdrawal and review retention, abuse controls and lock contention before public use.

## Phase 6 mock examination controls

Require verified active accounts and live sessions. Resolve learner IDs from the authenticated actor. Never accept client clocks, score fields, timer overrides, pool selectors or arbitrary revision lists. The existing practice network bucket also covers examination routes. Monitor contention and content harvesting before releasing review. Keep bearer tokens, answer payloads, attempt results and review out of logs and shared caches. Restrict database roles and trigger ownership.

Account then attempt locking, database time and whole-attempt optimistic versions protect saves and finalization. Worker recovery relies on PostgreSQL rollback and row locks. Audit actual database clock synchronization, stuck sweeps, pool sizing, retention and backup erasure. Scores are educational only. No identity documents, surveillance or eligibility decisions. Production rights and translation review, security testing and performance validation remain open.

## Phase 7 learner analytics

Derive ownership from the verified account and live session on every request. No staff learner selector or guest analytics exists. Completion requires Origin and CSRF protection. Dashboard routes and completion share a dedicated PostgreSQL limit of 240 requests per network address per ten minutes, separate from exam saves. Maintain trusted proxy configuration and no-store responses.

Treat timestamps, topic weaknesses, scores and completion records as private learner information. Exclude these, bearer credentials and query strings from telemetry. Timezone is supplied per request and is not profile data. Reject unknown zones and oversized windows. Preserve account cascade deletion, assess backup retention and verify database trigger privileges before launch.

The application composes current missed prompts through questions after restricting misses to owned practice evidence. No mock-only identities, answer keys, invalid explanations or unapproved lessons appear in those prompts. Progress receives only evidence and curriculum metadata. Educational indicators carry no official prediction. Review accessible bilingual labels and privacy language before public display.

## Phase 8B native sessions

[Mobile authentication](MOBILE_AUTHENTICATION.md) preserves the browser boundary. Origin and CSRF remain mandatory for writes, including resend. Native code can supply Origin, so it provides no proof of app identity. Authenticate with existing credentials and revalidate live sessions on the backend. Preserve rotation, used-token family revocation, password-reset invalidation and existing rate limits.

Never log email links, cookie headers, bearer values, passwords or response bodies. Keep OS backups excluded and protect the refresh secret with platform storage. Restrict HTTP to local development. Validate real secure-storage behaviour, reinstall and locked-device handling before release. Offline erasure cannot revoke a server session. A failed local deletion requires retry and a lost rotation response may invalidate the family on retry.

## Phase 8G account controls and guidance

- Scope profile, sessions and learning data to the active authentication generation. Match the in-memory access token’s session ID against the server list only as a display and ordering hint. Backend ownership checks authorize every revocation. The bulk control covers only listed sessions and may partially succeed. Confirm destructive actions and refresh after ambiguous failures.
- Use the profile version for conditional writes. Keep fresh deletion proof in transient form state, clear it on submission and never automatically retry DELETE /me. A 401 prompts a separate session check. On confirmed closure or current-session revocation, drain any in-flight refresh, clear credentials and invalidate learner data. A storage failure keeps the shell locked. A 202 acknowledges closure and queued erasure. Verify worker completion and backup handling separately.
- Device settings contain only language, theme and bold text. Test Android SharedPreferences and iOS UserDefaults on hardware, including restart, reinstall, platform privacy declarations and account changes. Never store identifiers, session lists, credentials, check marks or learning history in preferences.
- Public guidance uses the publication-filtered list and detail endpoints and requires exact source revisions. Refresh on resume and UTC date rollover. Confirm the full external URL and recheck the guide, references and target before handoff. Allow only HTTPS and the exact hosts www.canada.ca, ircc.canada.ca, www.ircc.canada.ca and laws-lois.justice.gc.ca. Reject credentials, ports, deceptive authorities, whitespace and backslashes. Pass only the URL to the platform. Further browser redirects are outside app control.
- All in-app privacy and terms text remains draft material. Require independent legal, privacy, bilingual and accessibility review, verified support contacts, current rights and publication approval before release. No immigration records, identity documents or checklist submissions are accepted.

## Phase 8H regression boundary

The mobile provider scopes secure refresh storage to environment and origin. The session controller keeps bearer credentials in memory, shares an in-flight rotation and locks on failed local erasure. Android disables application backup and restricts debug HTTP to local aliases. Display preferences use theme, locale and bold keys. Release configuration requires a production HTTPS origin. Source inspection cannot establish native storage or device log behaviour.

The isolated identity tests check captured logs for email, verification token, refresh secret and password, reject refresh replay and verify loss of access after reset, logout and deletion. Erasure tests exercise worker routines separately from the running development worker. Review native logs, backup exclusion, account switching, revocation after restart and operational erasure independently before release.

Keep synthetic8d- records within disposable testing databases. Use the editorial API and separate editor and reviewer credentials. Never export fixtures, copy test databases to shared environments or disable the non-testing visibility filter. See [regression evidence](testing/INTEGRATION_TEST_REPORT.md).

## Phase 9A browser administration

Staff sign-in requires existing password and TOTP checks. Login and cookie rotation are followed by live [staff authorization](architecture/ADMIN_AUTHORIZATION.md). Learners are denied even on direct routes. Only the server decides permissions. Registration accepts no role. The local helper is restricted to fresh synthetic identities in dedicated local admin databases. Keep it out of production packaging and keep enrollment files outside the frontend and repository.

The browser stores no bearer, refresh secret, password or MFA seed in web storage. Session expiry, account changes and logout invalidate the in-memory query cache. Web Locks serialize signed context and cookie mutations by origin. BroadcastChannel signals session changes without transmitting authentication data. A failed logout blocks automatic restoration and requires attention to cookie cleanup and remote revocation. Do not treat a lost network response as proof of revocation.

Maintain strict SameSite and HttpOnly cookies, Secure and __Host- names on HTTPS, exact Origin validation, signed CSRF, sensitive-log exclusion, access controls and refresh replay detection. Keep development on loopback with a separate browser profile. Never place credentials in Vite defines or frontend test artifacts. Before public hosting require dedicated HTTPS origin review, CSP and framing policy, dependency and XSS review, staff onboarding and factor recovery procedures, revocation monitoring, audit retention, accessibility and all existing legal and privacy gates.

## Phase 9B learning content

The server guards the [learning index and mutation contracts](API_DOCUMENTATION.md#phase-9b-learning-management) independently of navigation. Query kinds exclude questions. The client uses constrained relative paths and validated responses, plain text and React escaping. Never render author input as HTML. Context acquisition and editorial POSTs share the browser lock. No offline mutation queue or silent retries. A renewed session requires an explicit retry. Do not enter private notes, credentials or tokens in keys, rights records or reason codes.

Committed audit records contain the staff identifier, action, exact release reference, resulting state, time, reason code and server-generated request correlation. A failed audit insert aborts the mutation. No content body or credentials are added to these records. Independent bilingual, legal, source, rights, temporal, accessibility, privacy and security review remain mandatory.

## Phase 9C question confidentiality

Staff inventory and proposal reads enforce editor or reviewer roles. Answer keys belong in authorized editorial detail only during authoring. Keep drafts, previews and answer bodies out of logs, telemetry, audit reasons and browser traces. Render author text as escaped text. Existing origin, CSRF, MFA and session checks apply. Learner attempt delivery retains its existing answer projection.

Editorial writes share the release transaction and audit trail with actor, action, release reference, timestamp, outcome and request correlation. Failed writes cannot commit partial decisions. Stable pools, frozen snapshots and version checks protect historical records. Direct specification approval is forbidden. Submission checks current inventory and confers no authority to activate rules.

## Phase 9D review boundary

Only editor and reviewer sessions may inspect revision-specific history, sources and answer material. Global audit reads remain auditor-only. Review notes are retained, escaped and visible to editorial staff. Omit personal information, credentials and answer keys. Browser mutations use the existing exact Origin and CSRF checks. No automatic replay. The server checks independent authority and the version under the write lock. Publication requires a recorded bilingual approval for the same frozen revision and repeated [publication checks](architecture/PUBLICATION_POLICY.md).

Successful changes append the authenticated actor, reviewer context, release reference, previous state, outcome, action, reason, note, timestamp and correlation ID atomically. Rejected transactions commit no decision. Request logs retain status and correlation without request bodies. Existing database triggers prohibit audit updates and deletes. Keep trigger ownership separate from runtime privileges.

## Phase 9E official sources

Source URLs and guide handoffs use HTTPS with exact hosts www.canada.ca, laws-lois.justice.gc.ca, ircc.canada.ca and www.ircc.canada.ca. Reject credentials, ports, unrelated hosts, backslashes, embedded whitespace and control characters. The registry displays literal text and performs no server-side network requests or automatic navigation. Inspect official destinations and redirects independently.

Keep evidence references, licensing notes and staff decisions out of learner responses and logs. Draft dates and rights metadata remain author assertions until independent review. Approval and publication check verification, reuse evidence, attribution, restrictions and pinned dependencies under the existing transaction lock. Prior incomplete source metadata cannot support new decisions. Published withdrawal requires an explanation. [Verification policy](architecture/SOURCE_VERIFICATION_POLICY.md) applies alongside all existing release gates.

## Phase 9F untrusted imports

Editor-only endpoints stream at most 2 MiB into memory per upload. Accept uncompressed JSON or CSV with a declared matching media type. Enforce strict UTF-8, structural and record limits, duplicate property rejection, stable identities and exact pins. The service never executes fields, fetches a submitted URL or writes temporary uploads to disk. The testing namespace remains restricted. Use ingress body and rate limits in any future deployment.

Treat input as confidential, including question keys and answers. Keep it out of request logs, traces and storage outside authorized editorial snapshots. Export only validation metadata. The browser quotes CSV cells, doubles embedded quotes and prefixes formula-like values with an apostrophe. Protect downloaded reports and remove them when no longer needed.

Actor-bound confirmation includes file digest, version, format, selection and policy. Repeat validation inside the write lock. Never infer publication approval from a successful upload. [Bulk import guarantees](architecture/BULK_IMPORT_ARCHITECTURE.md) apply alongside existing independent bilingual review, legal evidence and licensing requirements.

## Phase 9G staff controls

Administrator grants are limited to account management and aggregate reporting in addition to ordinary self-service. Audit access remains separate. Enforce current role and session, staff MFA, signed browser context and exact Origin. Refresh does not renew the ten-minute sensitive operation window. Require coded reasons and transactional audit writes. No personal directory exports, email search, learner history views or impersonation.

See [protected accounts](architecture/ADMIN_USER_MANAGEMENT.md), [cohort limits](architecture/ADMIN_ANALYTICS.md) and [retention and download controls](architecture/AUDIT_LOG_POLICY.md). Review database privileges, export handling, retention and residual small-group inference before release.

## Phase 9H assurance

See the [control assessment](testing/SECURITY_ASSESSMENT.md), [dependency review](testing/DEPENDENCY_AUDIT_REPORT.md) and [open release gates](testing/PRODUCTION_READINESS_CHECKLIST.md). Test-only publication remains confined to disposable databases. Approval for administrative development grants no production privileges.
