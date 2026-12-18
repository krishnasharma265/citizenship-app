# Proposed feature-first layout

Design notation only. Create files when a working slice needs them. No directories in this tree have been scaffolded as part of the blueprint.

```text
backend/
  pyproject.toml
  Dockerfile
  alembic.ini
  migrations/
    env.py
    versions/
  src/citizenpath/
    bootstrap.py
    settings.py
    api/
      app.py
      errors.py
    modules/
      questions/
        public.py
        domain/
          question.py
        application/
          practice.py
          ports.py
        adapters/
          http.py
          persistence.py
    infrastructure/
      database.py
      unit_of_work.py
    integrations/
      email.py
    workers/
      run.py
  tests/
    unit/
    integration/
    api/
    architecture/
```

Questions illustrates the pattern. A simple feature may start with one file per layer. Add sibling features from the [module map](MODULE_RESPONSIBILITIES.md) in delivery order. Mirror ownership under tests. Keep migrations in one ordered history, with the owning module named in each change.

- Bootstrap constructs settings, transaction bindings, provider adapters and public interfaces. API and worker entry points use the same factories. No global mutable session or import-time connections.
- Feature HTTP adapters own route schemas. The outer API composes routers, middleware and error mapping. Persistence models and SQL stay with their owner. Infrastructure supplies shared technical mechanisms only.
- Integrations translate provider protocols. Workers claim jobs and dispatch typed commands through the root. Neither area owns business rules.
- Pytest architecture checks inspect imports for forbidden layer dependencies and cycles. Allow other features only through public contracts and explicit composition bindings. Avoid global repositories, generic service locators and shared business entities.
