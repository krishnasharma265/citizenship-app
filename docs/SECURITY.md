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

Public selection uses allowlisted fields and opaque option identifiers. Learners cannot choose the mock pool. Keep mock material out of public data exports, search indexes, logs and future model context. Review prose and option ordering for accidental clues. No public route grades an answer.

Render content as text. The service validates specific HTTPS government hosts without making requests to supplied URLs. Check URLs and redirects manually at review. Set ingestion size and rate limits at the deployment edge. Protect database DDL and trigger ownership separately from runtime access. Exercise emergency source withdrawal before release. Treat staff UUIDs and audit metadata as restricted information.
