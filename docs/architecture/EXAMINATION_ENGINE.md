# Canadian mock examination engine

CitizenPath provides independent rehearsal. Scores have no official effect. The service collects neither government ID nor webcam data.

## Specification and ownership

Revision 1 is a reviewed code configuration in examinations/service.py. It activates on 2026-12-18 UTC for CitizenPath. [Evidence B4 and B](../research/legal/SOURCES.md) supports 20 multiple-choice or true/false items, English or French, 45 continuous minutes and a pass at 15 correct. Timer expiry submits saved answers even during disconnection. Uniform random selection without replacement from the approved mock pool is a CitizenPath policy. No official question bank or official topic distribution is claimed.

Change rules by reviewing the evidence, incrementing the revision, setting publication status and an inclusive start and optional exclusive end, and testing threshold and timing boundaries. Deploy coordinated API replicas. Each attempt stores its full immutable specification snapshot. New revisions affect only new attempts. Preserve readers for older snapshot formats.

The FastAPI adapter provides authentication, CSRF, throttling, ETags and commit control. The examination service owns transitions and depends on a store protocol, the questions MockBank and the progress Recorder. PostgreSQL adapters implement persistence. The composition root supplies the same transaction to all three.

```mermaid
stateDiagram-v2
    [*] --> IN_PROGRESS: Sufficient published mock inventory
    IN_PROGRESS --> IN_PROGRESS: Valid save before deadline
    IN_PROGRESS --> COMPLETED: Manual or timeout with safe pins
    IN_PROGRESS --> INVALIDATED: Finalization finds unsafe pins
    COMPLETED --> [*]
    INVALIDATED --> [*]
```

## Locking and recovery

1. Authentication locks the account. Creation replays by learner and UUID or draws distinct identities from current mock releases. The database checks pool, supported formats, effective and review dates and transitive publication. Option permutations are generated once. No partial attempt is written on shortage.
2. Lock the owned attempt row before reading PostgreSQL clock_timestamp(). Accept a save only before deadline, with matching version, position, revision and choice. The version covers the whole attempt. A stale client must reload saved answers. The clock never pauses.
3. Submit and sweep use the same finalizer. A worker cycle selects a due account with FOR UPDATE SKIP LOCKED, then locks the attempt and rechecks time. Each transaction handles one attempt. An interrupted transaction releases its locks, leaving the due row eligible on restart. A delayed sweep cannot extend the answer window. GET can report awaiting_finalization. POST submit also settles overdue attempts.
4. A shared transaction lock excludes publication changes during grading. Questions validates each exact pin and resolves sources. Only a superseded question with an otherwise identical currently published replacement, including unchanged dependency revisions and rights metadata, can survive replacement. The original revision remains pinned. Invalid content yields no score or events. A later withdrawal hides the entire review while retaining historical totals.
5. Completed results include all unanswered items as incorrect. Time taken stops at the earlier of submission and deadline. Each question contributes one mock observation, including unanswered questions. The event ID is derived from attempt and revision. Result and evidence commit together. Duplicate submission reads the existing outcome. Completed review reconstructs authorized feedback from immutable content.

## Operational limits

Selection uses PostgreSQL random ordering. Measure query cost, worker backlog, lock wait, transaction latency and shared rate limits with representative inventories. Monitor repeated failures on the oldest due row. Response delivery can lag the logical deadline. Validate browser reconnect and accessible countdown behaviour before launch. See [security](../SECURITY.md), [storage](../DATABASE_DESIGN.md) and [HTTP contract](../API_DOCUMENTATION.md).
