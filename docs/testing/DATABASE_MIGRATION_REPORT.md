# PostgreSQL migration rehearsal · Phase 9H

On 2026-12-20 a private PostgreSQL 18 cluster listened on loopback 55433 with temporary credentials. No active database was touched. Head remains `ca907ac017ab`. No schema change was needed.

- Empty cp_test upgraded to head. The migration tests repeat upgrade and check Alembic metadata.
- On empty cp_admin_test run `alembic upgrade 9ec0039a5560`, seed 100 synthetic pending French accounts and run `alembic upgrade b9f14ec31501`. A custom-format dump restored all 100 into a separate database. This simulates the progress and import schema baselines using current migration files.
- Only on this throwaway copy, a deliberately conflicting administration_event table interrupted upgrade. Alembic remained at b9f14ec31501 and registered_at was absent. Removing the fixture conflict and retrying upgrade and check succeeded. All 100 accounts retained French locale and null registration dates. Seven reporting indexes existed.
- A separate populated head dump restored atomically. Counts agreed across all 28 public tables, including 160 accounts, 11,489 releases, 289 published releases, 12,528 editorial events and eight attempts. Restored schema had 25 foreign keys, zero unvalidated constraints and zero invalid indexes. Integration tests exercise frozen revisions, evidence, exams and audit records. Count comparisons alone cannot prove byte equality.

## Active migration runbook · separate authorization required

Obtain owner authorization, approved maintenance window, protected backup storage, matching PostgreSQL tools and a recovery operator. Check current revision against the reviewed migration chain. Rehearse first with a protected copy and disabled external delivery. Record lock duration and disk headroom. Stop API writes, jobs and workers for the final backup. Keep them stopped until acceptance.

From backend use the locked virtual environment. Use protected libpq service definitions for ACTIVE_SERVICE and REHEARSAL_SERVICE. Provision a **new empty** rehearsal database with matching extensions and roles. Set ACTIVE_ENV and REHEARSAL_ENV to private shell files containing the corresponding application settings including the asyncpg URL. Check each target identity with the operator before switching. BACKUP_DIR must be encrypted, private and outside the checkout.

```bash
set -euo pipefail
umask 077
source .venv/bin/activate
export PGSERVICE="${ACTIVE_SERVICE:?}"
psql -X -v ON_ERROR_STOP=1 -c 'SELECT current_database(), current_user, version_num FROM alembic_version'
run=$(mktemp -d "${BACKUP_DIR:?}/migration.XXXXXXXX")
pg_dump -Fc -f "$run/before.dump"
sha256sum "$run/before.dump" > "$run/checksum"
sha256sum -c "$run/checksum"
pg_restore --list "$run/before.dump" > "$run/contents"
counts() {
  psql -XAt -v ON_ERROR_STOP=1 <<'SQL'
select format('select %L,count(*) from %I',tablename,tablename)
from pg_tables where schemaname='public' order by tablename
\gexec
SQL
}
counts > "$run/original"
export PGSERVICE="${REHEARSAL_SERVICE:?}"
psql -X -c 'SELECT current_database(), current_user'
pg_restore -e -1 -d "service=$PGSERVICE" "$run/before.dump"
counts > "$run/restored"
diff -u "$run/original" "$run/restored"
( source "${REHEARSAL_ENV:?}"; alembic current; alembic upgrade ca907ac017ab; alembic check )
```

Verify retained IDs, audit continuity, publication states, permissions and pinned results on the upgraded rehearsal target. Confirm the frozen application revision has a single matching head. Stop on any discrepancy. Obtain explicit go-ahead for the active step.

```bash
export PGSERVICE="$ACTIVE_SERVICE"
sha256sum -c "$run/checksum"
( source "${ACTIVE_ENV:?}"; alembic current; alembic upgrade ca907ac017ab; alembic check; alembic current )
psql -X -v ON_ERROR_STOP=1 -c 'SELECT count(*) FROM pg_constraint WHERE NOT convalidated' -c 'SELECT count(*) FROM pg_index WHERE NOT indisvalid'
counts > "$run/after"
diff -u "$run/original" "$run/after" || echo 'Review every table delta before reopening'
```

Review expected new tables and every existing-row change. Require zero invalid constraints and indexes. Start the matching API privately, check live and ready, then verify read-only staff and learner projections before starting workers and reopening traffic. On failure keep writes closed, preserve evidence and inspect the revision. If rollback is required, restore the verified archive into another clean database, compare counts and switch the previous application and worker configuration to that verified copy under operator approval. Never overwrite the original or force downgrade. Reconcile any post-backup writes before reopening.
