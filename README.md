# CitizenPath Canada

Phase 7 adds learner progress, lesson completion and descriptive analytics to practice and timed Canadian mock examinations. CitizenPath is an independent Canadian study tool with no government affiliation.

## Local Docker Compose

Use Docker Compose v2 or later. From the repository root create a local `.env` once. The following command refuses to overwrite an existing file. For an existing file add both passwords and the two application keys from [.env.example](.env.example) manually. Use independent random hex strings so the Compose URL needs no escaping.

```sh
python3 - <<'PY'
from pathlib import Path
import secrets, base64
with Path(".env").open("x") as out:
    Path(".env").chmod(0o600)
    for line in Path(".env.example").read_text().splitlines():
        if line.startswith("CITIZENPATH_ENVELOPE_KEY="):
            line += base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
        elif line.startswith("CITIZENPATH_JWT_KEY="):
            line += secrets.token_hex(48)
        elif line.startswith("POSTGRES_") and line.endswith("PASSWORD="):
            line += secrets.token_hex(32)
        print(line, file=out)
PY
docker compose up --build --wait backend
docker compose exec -T backend alembic upgrade head
docker compose exec -T backend alembic check
docker compose up --wait worker
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
```

Both probes should return HTTP 200 with `{"status":"ok"}`. Readiness checks connectivity and returns a generic 503 during database failure. Liveness is independent. Neither probe verifies migration currency. Development API docs are at `/docs`. Keep probe routes internal in deployment.

`docker compose --profile test down` stops the services and retains the development volume. PostgreSQL initializes credentials on first volume creation only. Changing the environment later does not rotate existing database credentials. Do not remove a volume containing needed data.

## Run Python on the host

Use uv 0.13.12 and Python 3.14. With the API container stopped, start only PostgreSQL. The shell examples assume the trusted local file generated above. Never source untrusted files.

```sh
docker compose up --wait postgres
set -a
. ./.env
set +a
export CITIZENPATH_DATABASE_URL="postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@127.0.0.1:55432/${POSTGRES_DB}"
cd backend
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked uvicorn citizenpath.bootstrap:create_app --factory --no-access-log
```

Stop with Ctrl+C. Keep raw server access logging disabled to avoid logging queries. The app reads process variables, never automatically reads local files. Constructor overrides win. Compose constructs its own internal URL using host `postgres` on port 5432. Runtime credentials and schema-owner credentials must be separated for deployment. Compose uses a single local bootstrap role.

## Settings

All application variables have prefix `CITIZENPATH_`.

| Suffix | Default | Meaning |
|---|---|---|
| ENVIRONMENT | development | development, testing or production |
| LOG_LEVEL | INFO | INFO, WARNING or ERROR |
| TRUSTED_HOSTS | `["localhost","127.0.0.1"]` | JSON array of explicit hosts. Keep 127.0.0.1 for the Compose probe. Production needs an explicit service hostname and disables docs. |
| DATABASE_URL | required | PostgreSQL URL with asyncpg driver, user, password, host and database. Percent-encode credentials in a manually supplied URL. Optional ssl query parameter. |
| POOL_SIZE | 5 | 1–100 retained connections per process |
| MAX_OVERFLOW | 5 | 0–100 extra connections per process |
| POOL_TIMEOUT | 5 | Seconds waiting for a pooled connection, above zero through 120 |
| CONNECTION_TIMEOUT | 3 | Seconds connecting, also the overall readiness budget, above zero through 120 |

## Integration tests and quality checks

From the repository root with the local file prepared

```sh
docker compose --profile test up --wait postgres-test
export POSTGRES_TEST_PASSWORD="$(sed -n 's/^POSTGRES_TEST_PASSWORD=//p' .env)"
cd backend
uv sync --locked
uv run --locked pytest -ra
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
cd ..
docker compose --profile test stop postgres-test
```

The suite uses the dedicated `cp_test` database on loopback port 55433 with temporary storage. Without the test password, PostgreSQL integration tests skip. CI provisions a separate PostgreSQL service. See [database design](docs/DATABASE_DESIGN.md), [verification](docs/TEST_REPORT.md), [decisions](docs/DECISIONS.md) and [progress](docs/PROGRESS.md).

## Accounts and mail

Follow the [identity API](docs/API_DOCUMENTATION.md) for registration, verification, sessions and deletion. Run the API and worker from the same release after applying the migration. The worker polls PostgreSQL every two seconds when idle. For host execution export the same variables in a second terminal and run `uv run --locked python -m citizenpath.workers.run` from backend. Stop the worker before reverting a schema.

For an existing Phase 2 local file, preserve database credentials. Append the missing key lines once with the following command. Keep this file private and never commit it.

```sh
python3 - <<'PY'
from pathlib import Path
import secrets, base64
p = Path(".env")
old = p.read_text()
assert "CITIZENPATH_JWT_KEY=" not in old and "CITIZENPATH_ENVELOPE_KEY=" not in old
with p.open("a") as out:
    print("\nCITIZENPATH_JWT_KEY=" + secrets.token_hex(48), file=out)
    print("CITIZENPATH_ENVELOPE_KEY=" + base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(), file=out)
PY
```

Use http://localhost:8000 as browser origin during development. Development mail is encrypted in the worker container under /tmp/citizenpath-mail. For synthetic local accounts only, inspect the latest development message in a private terminal using the command below. It displays a live one-time credential. Avoid screen sharing, logs and real addresses. Remove the development container to discard its local mailbox.

```sh
docker compose exec -T worker python - <<'PY'
from pathlib import Path
from cryptography.fernet import Fernet
from citizenpath.settings import Settings
s = Settings()
assert s.environment == "development" and s.mail_mode == "development"
mail = max(Path("/tmp/citizenpath-mail").iterdir(), key=lambda p:p.stat().st_mtime)
print(Fernet(s.envelope_key.get_secret_value()).decrypt(mail.read_bytes()).decode())
PY
```

No frontend is included. Submit the fragment value to the appropriate verification or reset endpoint. Test suites use a process-local memory mailbox. Production requires a trusted HTTPS public origin, SMTP mode, implicit TLS server, login credentials and a configured sender. See [.env.example](.env.example) and [security](docs/SECURITY.md). Do not use local Compose credentials or mail settings in production.

## Phase 4 content

Run migrations before serving content. No sample data is seeded on startup. From backend/ validate the [sample](backend/content/canada.demo.json) locally or use a provisioned MFA editor for server operations.

```sh
uv run python -m citizenpath.import_content content/canada.demo.json
uv run python -m citizenpath.import_content content/canada.demo.json --dry-run
uv run python -m citizenpath.import_content content/canada.demo.json --apply
```

All new records start as drafts. Empty learner lists are expected until independent approval. See [content authoring](docs/CONTENT_AUTHORING_GUIDE.md), [content model](docs/architecture/CONTENT_MODEL.md) and [API](docs/API_DOCUMENTATION.md). The shipped sample is for development only. There are no practice attempts, scoring or mock delivery endpoints.

## Phase 5 practice

Use the existing backend, PostgreSQL and worker setup above. Apply `alembic upgrade head` from the locked backend environment before starting the API and keep the worker running for guest cleanup. No new dependencies or configuration keys are required.

Get the CSRF context and send a JSON POST to `/api/v1/practice/sessions` with `{"locale":"fr","length":1}`. Keep the returned guest token in memory or authenticate with a bearer token at creation. The [API contract](docs/API_DOCUMENTATION.md#phase-5-practice) covers resumption and answers. With only the draft bundle, expect HTTP 409. For the automated round trip use the isolated test database instructions above and run `.venv/bin/pytest tests/test_practice.py -q` from backend. Never publish demo content to enable practice.

## Phase 6 mock examinations

Use the existing PostgreSQL, API and worker services. Apply migrations from the configured backend environment with `.venv/bin/alembic upgrade head`. Run the API and `.venv/bin/python -m citizenpath.workers.run` against the same database. No new dependencies or secrets are required.

An authenticated learner starts with `POST /api/v1/attempts`, a fresh UUID Idempotency-Key, Origin, CSRF context and `{"locale":"en"}` or `{"locale":"fr"}`. Keep the attempt ID, server deadline and ETag. See [HTTP examples](docs/API_DOCUMENTATION.md#phase-6-mock-examinations) and [engine design](docs/architecture/EXAMINATION_ENGINE.md).

Expect 503 until 20 distinct eligible mock questions are published. The demo bundle remains a draft. For development, run `.venv/bin/pytest tests/test_examinations.py -q` against the isolated test database described above. The suite constructs synthetic inventory through the publication workflow.

## Phase 7 learning progress

From the configured backend environment run `.venv/bin/alembic upgrade head` before starting the API and worker. Existing practice and mock evidence is immediately usable. No aggregate rebuild, dependency installation or new service is needed. Verify system IANA timezone data on deployment hosts.

With a verified learner bearer token, request `GET /api/v1/me/progress?timezone=America%2FToronto`. To record a lesson, fetch `GET /api/v1/lessons/{key}` and send its revision_id to `PUT /api/v1/me/completions/{revision_id}` with the same bearer, Origin and CSRF credentials. An empty curriculum produces null completion percentages. Use the isolated PostgreSQL test setup for `.venv/bin/pytest tests/test_progress.py -q`.

See [dashboard routes](docs/API_DOCUMENTATION.md#phase-7-progress), [metrics and threshold configuration](docs/architecture/PROGRESS_ENGINE.md) and [evidence contract](docs/architecture/LEARNING_EVIDENCE_CONTRACT.md). Readiness only summarizes study targets.

## Phase 8H integration

Use the [isolated PostgreSQL tests](#integration-tests-and-quality-checks) and [Android setup](mobile/README.md#phase-8h-android-setup). Run the full suite on a fresh disposable test database. From backend/ use `uv run --locked pytest -q tests/test_mobile_inventory.py tests/test_mobile_exam.py` for the bilingual editorial fixtures. These tests leave short-lived test records until the disposable database is discarded. Never copy them into the regular catalogue.

See [integration evidence](docs/testing/INTEGRATION_TEST_REPORT.md), [device status](docs/testing/DEVICE_TEST_REPORT.md) and [release gates](docs/testing/RELEASE_READINESS.md).

## Phase 9A staff administration

The [admin workspace](admin/README.md) uses the existing FastAPI session and permission system. Run it on localhost:5173 with an isolated development API on port 8001. Follow [private provisioning](docs/architecture/ADMIN_AUTHORIZATION.md) for local staff credentials. The [architecture](docs/architecture/ADMIN_ARCHITECTURE.md), [design system](docs/architecture/ADMIN_DESIGN_SYSTEM.md) and [test report](docs/TEST_REPORT.md) describe current scope. Phase 9B enables [learning content management](admin/README.md#learning-content). Full reviewer and audit dashboards remain planned. No public deployment or production provisioning is included.

## Administration stabilization · Phase 9H

See the [isolated integration results](docs/testing/ADMIN_INTEGRATION_REPORT.md), [admin setup](admin/README.md) and [production checklist](docs/testing/PRODUCTION_READINESS_CHECKLIST.md). Setup commands here are for isolated development. Any active migration requires separate authorization and the [backup and restore procedure](docs/testing/DATABASE_MIGRATION_REPORT.md).
