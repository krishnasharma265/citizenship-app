# CitizenPath staff workspace

The workspace supports staff MFA sign-in, session restoration, sign-out, a permission-aware overview and a searchable list of the current account's sessions. Learning content, question banks and exam proposals are available to editors and reviewers. Review supports independent decisions and publication. Administrators manage accounts and analytics. Auditors inspect the combined audit timeline.

[Architecture](../docs/architecture/ADMIN_ARCHITECTURE.md) · [Access and provisioning](../docs/architecture/ADMIN_AUTHORIZATION.md) · [Design](../docs/architecture/ADMIN_DESIGN_SYSTEM.md) · [Verification](../docs/TEST_REPORT.md)

## Workstation

Use Node 22.23.2 and the committed package-lock.json. npm 10.9.8 failed during initial peer resolution. The local npm 11.21.3 invocation avoids a global upgrade. From admin/ run the following.

```sh
npx --yes npm@11.21.3 ci
npm run lint
npm test
npm run build
```

The build runs strict TypeScript checks and writes dist/. Keep that directory local. Use a current browser with Web Locks, BroadcastChannel and storage enabled. Use a dedicated browser profile. Cookies are shared across ports on the same host. Keep other localhost applications out of this profile.

## Local service

Use the existing PostgreSQL installation and locked backend environment. Use an isolated local role with permission to create and migrate a **fresh** cp_admin_dev database. Do not point at mobile, shared or production data. The following Bash example uses a private file outside the repository. Supply a dedicated local development role and a hex password when prompted. Use the correct loopback port for your local PostgreSQL. The example defaults to the project's local development port.

```bash
cd backend # from repository root
uv sync --locked
umask 077
D="$HOME/.local/state/citizenpath-admin"
mkdir -m 700 -p "$D"
read -rp 'PostgreSQL role: ' PGUSER
read -rsp 'Local hex password: ' PGPASSWORD
echo
export PGUSER PGPASSWORD PGHOST=127.0.0.1 PGPORT=55432
createdb cp_admin_dev
.venv/bin/python - "$D/env" <<'PY'
import os, shlex, sys, secrets
from cryptography.fernet import Fernet
from sqlalchemy import URL
url = URL.create("postgresql+asyncpg", os.environ["PGUSER"], os.environ["PGPASSWORD"],
                 "127.0.0.1", int(os.environ["PGPORT"]), "cp_admin_dev")
with open(sys.argv[1], "x") as f:
    for key, value in dict(DATABASE_URL=url.render_as_string(hide_password=False),
                           ENVIRONMENT="development", PUBLIC_ORIGIN="http://localhost:5173",
                           MAIL_MODE="development", JWT_KEY=secrets.token_hex(48),
                           ENVELOPE_KEY=Fernet.generate_key().decode()).items():
        print("export CITIZENPATH_"+key+"="+shlex.quote(value), file=f)
PY
unset PGPASSWORD
source "$D/env"
.venv/bin/alembic upgrade head
.venv/bin/python tools/provision_admin.py editor "$D/editor.json"
.venv/bin/uvicorn citizenpath.bootstrap:create_app --factory --no-access-log --host 127.0.0.1 --port 8001
```

Follow the [private enrollment steps](../docs/architecture/ADMIN_AUTHORIZATION.md) before signing in. For later API starts, source the same private env file from backend/ and rerun only the uvicorn command. Keep secrets out of Vite's environment. In a separate terminal in admin/ run `npm run dev` and visit **http://localhost:5173**. Use exactly this origin. The Vite proxy forwards /api/v1 to FastAPI on loopback port 8001. Avoid using 127.0.0.1 in the browser and never rewrite Origin. Stop the two foreground services with Ctrl+C. Port 8000 remains available to the Android development API.

## Browser integration

Use a disposable cp_admin_test database on the existing isolated PostgreSQL test service. Follow the same bootstrap procedure with a separate private directory, replacing cp_admin_dev with cp_admin_test, setting ENVIRONMENT to testing, and using the test service port and credentials. Apply migrations. Replace the single editor command with the following from backend/.

```bash
for role in editor reviewer learner auditor administrator; do
  .venv/bin/python tools/provision_admin.py "$role" "$D/$role.json"
done
.venv/bin/python tools/provision_admin.py editor "$D/author.json"
.venv/bin/python tools/provision_admin.py reviewer "$D/independent.json"
.venv/bin/python tools/provision_admin.py editor "$D/bank.json"
.venv/bin/python tools/provision_admin.py editor "$D/legal.json"
.venv/bin/python tools/provision_admin.py editor "$D/bulk.json"
.venv/bin/python tools/provision_admin.py reviewer "$D/bank-reviewer.json"
.venv/bin/python tools/provision_admin.py auditor "$D/logs.json"
```

Run the API on 8001 with that environment. Keep 5173 free for Playwright. In a separate terminal from admin/ run `CP_TEST_DIR=/absolute/path/to/private/test-directory npm run e2e` with Google Chrome installed. Use only disposable identities. Playwright reads the twelve files and generates current codes with the backend's locked pyotp. Allow a fresh 30-second TOTP time step before reusing any fixture. Traces, video and screenshots are off. Stop the API and discard the disposable database and private files after testing. Never reuse fixture secrets in development or production.

## Learning content

Apply the backend migration with `.venv/bin/alembic upgrade head` before using the new API. Open **Learning content** at /editorial. The four tabs list revisions, including earlier drafts. Search by key or either title. Use status filters to locate a published version when a newer draft exists. The position field controls ordering within the public list. Ties use the stable key.

1. Start with a source revision in **Legal and sources** or use the [existing editorial workflow](../docs/CONTENT_AUTHORING_GUIDE.md). An empty database has no sources. The editor cannot invent an approved source. Never promote demo data.
2. Create a chapter, then topics, concepts and lessons. Choose exact revisions in each picker. A topic determines the chapter for a lesson. Select concepts and optional prerequisites as appropriate. Enter bilingual plain text and a review deadline. Leave rights pending and verification blank until checked.
3. Use **Preview** to compare both languages. **Validate draft** runs a rollback-only server import. **Save draft** commits the record. Save creates the next revision when editing. Old revisions retain their links. Verification and rights must be established again. Unsaved text is held in memory and can be lost when leaving the page.
4. Open the latest draft as its author and confirm **Submit for review**. Independent approval remains in the existing workflow. A draft or in-review dependency cannot satisfy the publication gate. Publishing a replacement can hide dependents pinned to a previous revision. Plan any dependent updates before approval.
5. Reviewers can inspect history and confirm **Withdraw revision** on published material. Check the direct reference count. Withdrawal also hides transitive dependents. No deletion or in-place restoration is provided.

The browser tests import a short-lived synthetic source and exercise author and reviewer roles against cp_admin_test. No editorial fixture belongs in the development or production catalogue.

## Question bank and examination specifications

Use a migrated, isolated database. At `/questions` select practice or mock before creating a question. The choice stays with the identifier. Pin sources and concepts from the learning workflow above. Supply both prompts, explanations and option translations, select one correct answer and preview both languages. Save creates an immutable revision. Submit the latest draft for independent review. Reviewers can withdraw a publication. Check eligible inventory again after withdrawals.

At `/specifications` compare the active rules with proposal history. Choose supported formats and languages, set the count, passing score, duration and dates, and pin official evidence. Shortages allow drafting but block submission. No proposal can change live exams. See [workflow and inventory calculations](../docs/architecture/ADMIN_QUESTION_MANAGEMENT.md).

## Editorial review and publication

Use a disposable migrated database. Open **Review** as an editor for read-only inspection or as a separate reviewer for decisions. Compare the pinned source and previous revision, inspect both languages and read the timeline. Give a decision note. Approval requires explicit verification and leaves content hidden. Reopen the revision in **Approved** to confirm publication separately. Withdrawal requires an explanation in every workspace.

See the [review procedure](../docs/architecture/EDITORIAL_WORKFLOW.md) and [publication gates](../docs/architecture/PUBLICATION_POLICY.md). Only exercise synthetic decisions under testing. Run the full Chrome suite with the twelve disposable identities above.

## Legal and sources

Open `/legal` as an editor or reviewer. Use **Official sources**, **Citizenship requirements** or **Guidance and roadmaps**. Filter Verification by **Needs reverification** to see the 30-day queue. Open a source for its exact dependents and hidden publications. Use Revision history for earlier evidence and review decisions.

Editors can validate, preview, save and submit bilingual revisions. Reviewers independently inspect evidence, attribution, restrictions and source scope. Approval and publication remain separate. Withdraw with a reason to archive published content. No URLs are fetched. See [authoring instructions](../docs/architecture/LEGAL_CONTENT_MANAGEMENT.md) and [verification policy](../docs/architecture/SOURCE_VERIFICATION_POLICY.md). Browser tests require the additional disposable legal.json editor fixture above.

## Bulk imports

Apply migrations through Phase 9G on an isolated, authorized database before starting the updated API. Sign in as an editor and open **Bulk imports** at `/imports`. The browser tests use the separate bulk.json editor above.

1. Download a [JSON](public/import-v1/example.json) or [CSV](public/import-v1/example.csv) example and inspect the [schema](public/import-v1/schema.json). The examples are synthetic testing fixtures. Use UTF-8 and keep each batch within 500 records and 2 MiB.
2. Choose mixed content or one type and select create, skip or revise. New revisions must be explicit. Choose the file and select **Validate file**. Review every warning, resolve errors and download the CSV report if needed.
3. Check the checksum, counts and policy. Select **Confirm import** and confirm **Import drafts**. Changes to the file or options require validation again. Review the completion receipt and revision IDs under **My import history**.
4. After a lost response, refresh history before retrying the same confirmation. Revalidate after expiry or a stale decision. Complete each batch before starting another. Review and publish through the existing independent workflow only when separately authorized.

See the [schema reference](../docs/architecture/IMPORT_SCHEMA_REFERENCE.md), [transaction model](../docs/architecture/BULK_IMPORT_ARCHITECTURE.md) and [performance report](../docs/testing/IMPORT_PERFORMANCE_REPORT.md).

## Staff operations

Use a disposable database at migration ca907ac017ab. Sign in with the MFA administrator fixture for **Users** and **Analytics**. Find an account by UUID prefix, inspect its lifecycle and sessions, choose a documented reason and confirm. Review the target again after a version conflict. Choose a UTC window for aggregate reporting or expand the daily totals below the chart.

Use an independent auditor at **Audit**. Filter by UTC dates, actor, action, resource, outcome or request UUID. Expand an event for details. Changes and CSV downloads require sign-in within ten minutes. Sign out and back in if prompted. Safeguard downloaded files and remove test copies after use. See [access rules](../docs/architecture/ADMIN_USER_MANAGEMENT.md) and [audit policy](../docs/architecture/AUDIT_LOG_POLICY.md).

## Phase 9H verification

Use all twelve private browser fixtures, including logs.json. Run `npm run lint`, `npm run typecheck`, `npm test`, `npm run build` and the Chrome procedure above. The narrow navigation test checks keyboard focus on open and after Escape, then switches both themes. Firefox received a separate smoke check. WebKit coverage remains open. See [integration results](../docs/testing/ADMIN_INTEGRATION_REPORT.md) and the [release checklist](../docs/testing/PRODUCTION_READINESS_CHECKLIST.md).
