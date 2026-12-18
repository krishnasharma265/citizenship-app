# System flows and failure behavior

## Register, verify and deliver

1. Authentication validates input and throttles the request. Within one transaction create the pending user, credential, expiring single-use token digest and notification intent. Return a generic acknowledgement even for an existing email.
2. A worker claims due delivery rows in a short transaction using row locks with skip-locked behavior. Set a lease token and expiry. Release locks before sending. Decrypt only the short-lived delivery envelope, check cancellation and expiry, send with a stable provider idempotency key where supported.
3. Mark success only for the current lease. On transient failure retry with bounded backoff and jitter. Expired leases are reclaimable. Terminal failures alert operations. A crash after sending can duplicate mail. Token consumption is atomic and single-use. Purge envelopes on success, cancellation, token consumption or expiry. Authentication calls notifications to cancel linked delivery on token use.
4. Verification activates the account. Recovery rotates credentials and revokes existing sessions. Never transmit credentials through the job system.

## Publish and withdraw

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> InReview
    InReview --> Rejected
    Rejected --> Draft: new revision
    InReview --> Published: independent approval
    Published --> Withdrawn: correction or rights issue
    Published --> Expired: review or validity cutoff
    Withdrawn --> [*]
    Expired --> [*]
```

A reviewer may approve only a submitted revision. Rejection preserves the frozen record and starts a new draft if edits are requested. An author submits a frozen revision with source, rights, language and review deadline. The owner checks expected version and the reviewer checks evidence and reuse. Approval and audit commit together. Replace the current release atomically. Editing released content creates a new draft. Expiry is evaluated on every read, even if background processing stops. A withdrawn reference immediately invalidates dependent displays and future selection. Historical identifiers and scores remain unless erasure applies. Hide invalid explanations. Reapproval requires a fresh revision.

## Practice and mock

Practice grades a served revision and records one observation for a signed-in learner within the same transaction. Guests receive feedback only. Completion of a lesson records a unique learner and lesson-revision pair.

```mermaid
sequenceDiagram
    participant L as Learner
    participant E as Examinations
    participant Q as Questions
    participant P as Progress
    participant D as PostgreSQL
    L->>E: Start with retry key
    E->>Q: Select approved distinct revisions
    E->>D: Store order, specification and deadline
    E-->>L: Prompts and server deadline
    L->>E: Save choice with expected version
    E->>D: Lock attempt and validate time
    L->>E: Submit or resume after deadline
    E->>D: Lock attempt and check terminal state
    alt Already finalized
        E-->>L: Return stored outcome
    else Valid pinned content
        E->>Q: Grade saved choices against pinned keys
        E->>P: Record unique mock observation
        E->>D: Commit score and progress together
        E-->>L: Score and permitted review
    else Unsafe revision
        E->>D: Invalidate attempt without score
        E-->>L: Offer fresh attempt
    end
```

Use database time after acquiring the lock. At or after deadline reject changes. A scheduled sweep or explicit submit finalizes the last saved answers once, including late submission. Reads may show awaiting finalization until the sweep runs. A resume client submits if time has elapsed. Retry after response loss returns the same attempt or score. Failed progress writes roll back finalization. Superseded but still safe content stays pinned. Check validity, withdrawals and review dates again before grading. Insufficient pool prevents start.

## Account deletion

After fresh authentication mark the user closing, revoke sessions and queue erasure atomically. New work checks lifecycle state. Worker invokes owner-specific purge commands in dependency order, cancelling deliveries and clearing learner data before removing the profile. Persist checkpoints for retries. Separate legally retained records under approved retention rules, pseudonymize audit links and reconcile restored backups against deletion records before reopening access.

## Future only

- Residency and eligibility require an approved effective policy for the supplied date and route. Missing evidence, disputed intervals, unsupported exceptions or expired policy stop the affected calculation. Return uncertainty, assumptions and a safe referral. A presence estimate alone cannot determine eligibility.
- Payments create a pending order before hosted checkout. Verify signed callbacks, deduplicate by provider and event, compare order, amount and currency and reconcile uncertain ordering with the provider. Update payment and entitlement atomically. Refunds and disputes follow explicit transition rules. Browser redirects never grant access.
