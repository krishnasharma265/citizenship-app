# Administration architecture · Phases 9A–9B

The [React application](../../admin/README.md) is an independent browser client of the existing Canadian modular monolith. It owns no database, authentication service, publication workflow or policy engine. The mobile client and its public contracts remain separate.

| Boundary | Responsibilities |
|---|---|
| src/main.tsx | One session controller and QueryClient per tab, startup restoration, protected shell, cross-tab invalidation and back-forward cache recovery |
| src/core/api.ts | Fixed same-origin /api/v1/ base, restricted relative paths, Axios timeout, AbortSignal, Zod validation and sanitized failures |
| src/features/auth | Form validation, session transitions, authorized reads, CSRF, refresh and logout |
| src/features/Shell.tsx | React Router, role-aware navigation, account confirmation, theme and workspace descriptions |
| src/features/overview | Query-backed self-session table, filtering and pagination |
| src/features/learning | Content tables, typed revision editors, exact reference pickers, previews, history, submission and withdrawal |
| src/ui and style.css | Dialogs, notices, branding and shared responsive styles |

Vite centralizes the loopback API target and strict development port. The client uses relative requests in every build. No browser secret, cross-origin credential forwarding or permissive CORS configuration is needed. A future hosted environment must serve the frontend and API under a reviewed HTTPS origin with history fallback for client routes. No deployment is authorized.

The dashboard requests only staff context and the caller's sessions. TanStack Query scopes results by session ID, cancels abandoned reads and clears its cache at identity boundaries. Session reads run on focus and at one-minute intervals while active. Network failure offers retry. Mutation replay is restricted to a new logout attempt after an explicit unauthorized response and matching session check. See [authorization](ADMIN_AUTHORIZATION.md).

The backend already supports editorial bundle import, per-revision detail, versioned actions and cursor-based audit retrieval. Existing staff permissions differ by operation. No aggregate dashboard, editorial queue listing, general staff directory, enrollment UI or delegated role management was added. Phase 9B adds a bounded learning revision index. Full publication and review tooling remains deferred.
