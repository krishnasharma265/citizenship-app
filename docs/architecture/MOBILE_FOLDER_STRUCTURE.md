# Flutter source layout

The mobile application is a separate client. All paths here are relative to mobile/.

| Path | Responsibility |
|---|---|
| lib/main.dart | Establish the Flutter binding and root ProviderScope |
| lib/app/application.dart | Initialize the localized splash, validate configuration and enter the router |
| lib/app/providers.dart | Scoped configuration, appearance, language, HTTP and credential bindings |
| lib/app/destination.dart, router.dart | Destination labels, canonical paths, error and back behaviour |
| lib/core/config/ | Immutable build configuration and URL validation |
| lib/core/network/ | Dio adapter, relative resource paths, cancellation and sanitized failures |
| lib/core/storage/ | TokenStore port and secure storage adapter |
| lib/design/ | Palette, spacing, typography, themes, controls and original vector artwork |
| lib/features/shell/ | Responsive application frame and navigation |
| lib/features/home/ | Welcome panel and toolkit links |
| lib/features/profile/ | Session-only appearance settings |
| lib/features/diagnostics/ | Development-only connectivity check |
| lib/l10n/ | English and French ARB inputs and generated Flutter localization classes |
| test/ | Configuration, transport, storage and widget tests |
| tool/previews.dart | Optional headless widget render utility |
| android/, ios/ | Native host projects and platform configuration |

## Adding a feature

Start with a real user operation and define its inputs, outputs and errors inside its feature. Put pure rules and repository interfaces in domain/, orchestration in application/, transport DTOs and adapters in data/, and routes, views and state bindings in presentation/ as needed. Add these directories only when there is code to own. Keep Flutter plugins and Dio outside domain rules. Connect adapters at the provider boundary. No feature imports another feature's private state.

The Study, Test and Progress destinations currently share an empty-state component. They have no business implementations. The profile destination exposes only in-memory display preferences. See [mobile architecture](MOBILE_ARCHITECTURE.md).
