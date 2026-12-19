# Mobile authentication · Phase 8B

The Android-first Flutter learner client uses the [identity contract](API_DOCUMENTATION.md) directly. No native bypass, shared app secret or second session database is required. The server remains authoritative for activation, MFA, expiry and revocation. Staff sign-in is outside this learner UI.

## Running locally

Follow [mobile setup](../mobile/README.md). With Android port reversal use `http://localhost:8000` for both BACKEND_ORIGIN and CITIZENPATH_PUBLIC_ORIGIN. The host must also be trusted by FastAPI. A different host spelling or port can pass liveness and still fail every write. Use a controlled mail worker and test mailbox. Development mail delivery and production SMTP are separate operational concerns.

## Account flow

The device language selects the initial English or French UI. A language override lasts for this app run and registration sends that locale. Existing accounts retain their server mail preference. Register with a 12–256 character password. For a pending account, resend requires its current password. Recovery also works for a pending mailbox owner.

Paste a complete same-origin /verify or /reset link with its #token= fragment, or just the token. The client never navigates to the link or reads the clipboard in the background. Submit explicitly. Verification and reset return to login. No automatic app links, embedded browser, or token-bearing navigation routes are configured. Confirm domain ownership and signing identities before introducing OS link routing.

## Session lifecycle

- ProviderScope owns the transport and session. Startup reads the environment and origin-specific secure storage entry. No entry opens welcome without a network call. A stored secret must rotate successfully before protected routes open.
- Each write independently fetches /auth/context, validates the cookie and matching body, then supplies the configured Origin, signed header and cookie. Only refresh adds the stored refresh cookie. Only authenticated reads and logout send a bearer. No redirects or ambient cookie jar.
- Access tokens and expiry stay in memory. Save the replacement refresh secret before publishing the new session. Android backup is disabled. iOS requests unlocked, device-only Keychain access.
- Use Session.get for protected reads. Resume checks /me. Refresh near expiry or on 401, sharing one in-flight exchange. Retry a rejected read once. No write replay. An invalid refresh or second unauthorized read clears local access. A lost rotation response can require fresh login because server reuse detection remains active.
- Restoration failures offer retry or local erasure. Logout blocks navigation, drains pending rotation, attempts server revocation and clears local state even offline. Local-only logout cannot guarantee remote revocation. Failed deletion locks the UI and offers retry. A device restart before successful deletion can leave the previous credential on disk.

## Before Phase 8C

Obtain owner approval for the next slice. Exercise the complete flow on Android with real Keystore, keyboard, accessibility services, network interruptions and process restarts. Confirm iOS signing, Keychain entitlements, device-only behaviour and VoiceOver on macOS hardware. Validate actual bilingual mail delivery and the chosen HTTPS origin. Keep release security, privacy, translation and content gates open. See [test evidence](TEST_REPORT.md).
