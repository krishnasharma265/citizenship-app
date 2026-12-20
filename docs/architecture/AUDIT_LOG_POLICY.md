# Audit log policy

Only auditors can read the combined timeline and export its metadata. It combines editorial decisions, import receipts and committed account and report actions. It does not cover every read or denied request. Actor, resource, UTC time, action, outcome and request UUID support investigation. Historical fields can be absent. Expand events for previous state and reason code or import policy. Editorial comments, uploads, answers and credentials are excluded.

Account mutations and their events commit together. An audit failure rolls back the operation. Exports log report type, reason and row count before returning data. A record confirms generation, not successful local storage. No application update or delete route exists. Database triggers reject row updates and deletes. Restrict runtime privileges against DDL, trigger bypass and truncation. Privileged database operators remain a trust boundary.

Use inclusive ranges of up to 90 UTC dates. Audit downloads contain at most 500 newest matches and omit reasons. Narrow filters if truncated. Analytics downloads contain a fixed metric set. Both use quoted, formula-escaped CSV generated in memory. Limit downloaded copies to the authorized purpose, restrict access and delete them when no longer required.

Account deletion leaves detached pseudonymous identifiers in immutable evidence. Treat them as sensitive. Never reconstruct an erased identity. No new automatic expiry is authorized. The query window is independent of retention. Before release obtain privacy and legal approval for purpose, retention periods, holds, backup expiry, secure disposal and handling erasure requests. No indefinite production retention decision is implied.
