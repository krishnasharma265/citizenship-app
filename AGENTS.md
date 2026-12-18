# CitizenPath project instructions

## Current scope

Canada is the exclusive target market by product-owner decision. Broad market research has stopped. Do not develop UK, US or other country pathways. Preserve all existing research and relative links. The existing Phase 4 backend is the starting point. Never recreate the discarded prototype or assume a working application exists.

## Approved architecture and implementation scope

Read [requirements](docs/PRODUCT_REQUIREMENTS.md), [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md), [delivery gates](docs/DEVELOPMENT_PLAN.md) and [progress](docs/PROGRESS.md).

The product owner approved the architecture and authorized Canadian educational content and question selection through Phase 4. See [D12](docs/DECISIONS.md). Keep the Python backend in backend/src/citizenpath and use the locked toolchain documented in [README](README.md). Follow the [authoring guide](docs/CONTENT_AUTHORING_GUIDE.md). Do not promote demo data to verified material. No attempts, scoring, progress, further feature modules, advanced services or deployment without further approval.

Maintain a feature-first modular monolith with Clean Architecture. The proposed backend uses Python, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Pydantic Settings, Docker and Pytest. Respect [module ownership](docs/architecture/MODULE_RESPONSIBILITIES.md) and [security gates](docs/SECURITY.md). Introduce modules only when needed. Keep payments, personalized assessments and advanced integrations deferred pending their own approval.

## Research authority

Initial legal research and competitor discovery are complete. Detailed legal verification, content licensing and examination verification remain pending.

- Use [Canada](docs/research/legal/CANADA.md) as the primary Canadian legal research reference. Retain [UK](docs/research/legal/UK.md), [US](docs/research/legal/USA.md) and [comparison](docs/research/legal/COUNTRY_COMPARISON.md) for historical context outside development scope.
- Preserve [Canadian competitor findings](docs/research/competitors/CANADA_COMPETITORS.md), [competitor sources](docs/research/competitors/SOURCES.md) and [limitations](docs/research/competitors/RESEARCH_GAPS.md). Competitor claims do not establish legal rules.
- Maintain [SOURCES.md](docs/research/legal/SOURCES.md) as the centralized legal evidence register.
- Track all outstanding verification requirements in [RESEARCH_GAPS.md](docs/research/legal/RESEARCH_GAPS.md).
- Treat documents in docs/archive/, including the [initial ChatGPT research](docs/archive/INITIAL_LEGAL_RESEARCH.md), as historical references only. They have no authority over current requirements.
- Never use an unverified legal rule to make a definitive eligibility decision.
- Preserve relative links when reorganizing research documents.
- Treat unverified legal rules as research data only. Never promote them to production logic, defaults or executable acceptance criteria. Require source, applicability, currency, rights and reviewer approval before publication.
