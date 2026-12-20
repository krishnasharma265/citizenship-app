# Bulk content import

## Boundaries

Editors with content:write use the [staff workspace](../../admin/README.md#bulk-imports). Reviewers, auditors and learners cannot stage, execute or browse another user's files or receipts. The existing reviewer dashboard and auditor-only decision log retain their permissions. Each committed release can be traced through the request correlation ID. The importer never submits, approves, publishes, withdraws or activates exam rules.

The FastAPI adapter checks authentication, Origin, CSRF, format and content encoding. It reads a bounded raw request into memory. The administration module decodes the [v1 contract](IMPORT_SCHEMA_REFERENCE.md), applies the existing discriminated document validators and computes a dependency plan. It uses Catalog for graph validation and draft creation. Feature modules retain ownership of snapshots. PostgreSQL stores receipt metadata and actual draft revisions. No uploaded files, temporary paths, background queue or third-party parsing service are involved.

## Validation

1. Choose format, content selection and collision policy. Decode strict UTF-8 with an optional BOM. Reject malformed envelopes, CSV headers, repeated JSON properties, unsupported documents and oversized input.
2. Validate each record with existing domain models. Resolve stable keys, pools, exact reference types and revision numbers against the database and other proposed records. Topologically order new dependencies and check the combined concept graph.
3. Report counts and logical record numbers. Errors block the whole import. Warnings flag evidence or date issues that may be corrected through later draft revisions. Valid means structurally acceptable for the selected draft operation. Human review remains mandatory.
4. Append a validated or invalid receipt. Dry runs change no content, dependencies or release audit records. Individual validation messages are returned to the editor in the current response only. Download the report before leaving the page.

## Confirmation and transaction

The browser invalidates its preview on file or configuration changes. Confirmation resends the original bytes with the import UUID. The server verifies actor, SHA-256, version, format, selection and policy under the existing transaction-scoped editorial advisory lock. The confirmation window is 15 minutes or UTC midnight, whichever comes first. Any committed editorial audit change invalidates outstanding previews, including edits unrelated to this batch. This conservative choice prioritizes consistency over parallel editor throughput.

Execution repeats parsing, validation and planning. A stale preview produces a terminal stale receipt and requires revalidation. A completed confirmation replay returns its original immutable receipt, including the original correlation ID. Two simultaneous executions serialize. A different preview cannot overwrite an existing key or repeat an already used revision. Skip may produce a successful zero-write batch.

A savepoint covers draft creation and per-revision audits. Domain or recoverable storage failures roll back the draft work before a failure receipt is attempted. A failure to persist the required success receipt rolls back the outer transaction including all drafts. A lost connection or failed receipt write can leave only a validation receipt. Check history and retry the identical confirmation if its outcome is unknown. For terminal failures correct the input or resolve the storage fault and preview again. File-level rejection before a usable preview produces an HTTP error without an import receipt.

## Scale and operation

Each HTTP batch is atomic. Split larger jobs in dependency order. Confirm each batch before previewing the next. No cross-batch rollback is provided. The [isolated measurements](../testing/IMPORT_PERFORMANCE_REPORT.md) support synchronous execution at the tested batch size. Before production, rehearse migration and recovery, test realistic concurrent catalogue workloads, set ingress rate and body limits, and agree receipt retention and access rules.
