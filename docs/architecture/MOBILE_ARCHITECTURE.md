# Mobile architecture · Phase 8A
For current startup, routing and credential behaviour see [Phase 8B authentication](../MOBILE_AUTHENTICATION.md). The foundation description below records Phase 8A.

The Android and iOS Flutter client is independent of the Canadian FastAPI deployment. The owner explicitly authorized a native foundation after the browser-first blueprint. The [backend HTTP contract](../API_DOCUMENTATION.md) remains unchanged. The foundation ships no study content, score logic or legal rules.

```mermaid
flowchart TD
    M[main and ProviderScope] --> S[Localized splash]
    S --> C{Build configuration valid?}
    C -->|No| E[Localized configuration error]
    C -->|Yes| R[GoRouter]
    R --> F[Responsive shell]
    F --> H[Home and empty destinations]
    F --> P[Display preferences]
    P -->|Development only| D[Manual connectivity check]
    D --> A[Scoped Dio adapter]
    A --> L[FastAPI health/live]
    M --> T[Lazy TokenStore binding]
    T --> K[Flutter Secure Storage]
```

## Boundaries and lifetime

The root ProviderScope owns state and dependency instances. Immutable provider definitions bind the build configuration, router, client, storage adapter, theme mode and language. The router and Dio transport dispose with their scope. Language and appearance initially follow the device and remain in memory after an override. A first-frame splash precedes validation. Connections and token reads are absent from startup. Invalid configuration displays a translated failure without echoing the supplied URL.

GoRouter maps /, /study, /test, /progress and /profile to one shared frame. A tab change replaces the location. Back from a secondary destination returns home. Unknown locations offer a localized return action. Widget-level presentation state belongs to its feature. [Folder structure](MOBILE_FOLDER_STRUCTURE.md) defines how future business layers enter the client.

Riverpod supplies state and dependency injection. Dio supplies timeouts and cancellation. GoRouter owns routing. Flutter Secure Storage supplies native credentials behind TokenStore. Flutter gen-l10n generates English and French delegates from ARB resources. The Flutter 3.50.3 template uses material_ui, which provides the Material widgets and localization delegate. Generated localization imports intl. Flutter Test and flutter_lints cover verification. Dependency resolution is pinned in mobile/pubspec.lock.

## Network and identity constraints

The Dio adapter accepts relative resource segments under /api/v1. The diagnostic is an explicit unversioned GET /health/live and accepts only a successful response with status equal to ok. The development control cancels pending work when disposed. Testing and production omit it. The adapter sets connection, send and receive limits, disables redirects and maps transport and HTTP failures to an enum without exposing server text. No credentials, cookies, logging interceptor or automatic retries are attached.

Release builds require production configuration with an explicit HTTPS origin. Build flags cannot store secrets. Android disables backup and allows narrow debug HTTP exceptions. The iOS adapter requests unlocked, device-only Keychain access. Storage keys are environment-scoped. No real credential is read or written in this phase.

The backend issues access JWTs plus rotating HttpOnly refresh cookies, checks Origin and requires a signed CSRF context for writes. A generic secure store alone cannot implement this protocol. Before implementing login, approve mobile cookie handling, CSRF renewal, trusted origins, in-memory bearer lifetime, serialized refreshes, session erasure and verification/reset links. Do not assume a raw refresh token in response JSON. Review [security gates](../SECURITY.md) and native entitlements on actual targets.

## Verification boundary

Configuration and transport tests use simulated failures. A separate local Dart-to-FastAPI smoke check exercises liveness. Widget tests cover both locales, settings, error states, large text and semantics. Secure storage uses its mock platform in tests. Device signing, actual Keychain and Android Keystore operation, screen-reader use, platform networking and native launch transitions require separate validation.
