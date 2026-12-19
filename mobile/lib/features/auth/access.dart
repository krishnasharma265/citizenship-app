import 'package:go_router/go_router.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../../design/components.dart';
import '../../design/landscape.dart';
import '../../design/theme.dart';
import '../../l10n/strings.dart';
import 'session.dart';

String _message(Strings t, Failure error) => switch (error) {
  Failure.offline || Failure.timeout => t.offline,
  Failure.storage => t.storageError,
  Failure.throttled => t.busyServer,
  Failure.invalid => t.invalidInput,
  _ => t.serviceError,
};

class SessionGate extends StatelessWidget {
  const SessionGate(this.session, {super.key});
  final Session session;
  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: session,
    builder: (context, _) {
      final t = Strings.of(context)!;
      final error = session.failure;
      return Scaffold(
        body: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: Column(
                children: [
                  const TrailMark(size: 64),
                  const SizedBox(height: 24),
                  if (error == null)
                    LoadingState(t.start)
                  else ...[
                    ErrorState(_message(t, error)),
                    if (session.state == SessionState.unavailable)
                      ActionButton(t.retry, onPressed: session.restore),
                    TextButton(
                      onPressed: session.logout,
                      child: Text(t.forget),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      );
    },
  );
}

enum _Step {
  welcome,
  language,
  register,
  login,
  verify,
  resend,
  recovery,
  reset,
}

enum _Notice { mail, verified, reset }

class Access extends ConsumerStatefulWidget {
  const Access({super.key});
  @override
  ConsumerState<Access> createState() => _AccessState();
}

class _AccessState extends ConsumerState<Access> {
  final email = TextEditingController(),
      password = TextEditingController(),
      link = TextEditingController();
  final form = GlobalKey<FormState>();
  var step = _Step.welcome;
  bool busy = false, visible = false;
  Failure? error;
  _Notice? notice;

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    link.dispose();
    super.dispose();
  }

  void move(_Step next, [_Notice? info]) {
    FocusScope.of(context).unfocus();
    password.clear();
    link.clear();
    if (next == _Step.welcome) email.clear();
    setState(() {
      step = next;
      visible = false;
      notice = info;
      error = null;
    });
  }

  String? token() {
    final value = link.text.trim();
    final pattern = RegExp(r'^[a-zA-Z0-9_-]{43}$');
    if (pattern.hasMatch(value)) return value;
    final uri = Uri.tryParse(value);
    final path = step == _Step.verify ? '/verify' : '/reset';
    if (uri == null ||
        !uri.hasAuthority ||
        !['http', 'https'].contains(uri.scheme) ||
        uri.origin != ref.read(clientProvider).origin ||
        uri.path != path ||
        !uri.fragment.startsWith('token=')) {
      return null;
    }
    final result = uri.fragment.substring(6);
    return pattern.hasMatch(result) ? result : null;
  }

  Future<void> submit() async {
    if (busy || !form.currentState!.validate()) return;
    setState(() {
      busy = true;
      error = null;
      notice = null;
    });
    final api = ref.read(clientProvider);
    final address = email.text.trim();
    final secret = password.text;
    final language = Localizations.localeOf(context).languageCode;
    try {
      if (step == _Step.login) {
        await ref.read(sessionProvider).login(address, secret);
        return;
      }
      final action = AccountAction.values.byName(step.name);
      await api.account(action, {
        if (needsEmail) 'email': address,
        if (needsPassword) 'password': secret,
        if (needsLink) 'token': token()!,
        if (step == _Step.register) 'locale': language,
      });
      if (!mounted) return;
      switch (action) {
        case AccountAction.register || AccountAction.resend:
          move(_Step.verify, _Notice.mail);
        case AccountAction.recovery:
          move(_Step.reset, _Notice.mail);
        case AccountAction.verify:
          move(_Step.login, _Notice.verified);
        case AccountAction.reset:
          move(_Step.login, _Notice.reset);
      }
    } on Failure catch (e) {
      if (mounted) setState(() => error = e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  bool get needsLink => step == _Step.verify || step == _Step.reset;
  bool get needsEmail => !needsLink;
  bool get needsPassword => step != _Step.verify && step != _Step.recovery;

  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    final locale = Localizations.localeOf(context);
    final welcome = step == _Step.welcome;
    final heading = switch (step) {
      _Step.welcome => t.welcome,
      _Step.language => t.onboard,
      _Step.login => t.login,
      _Step.register => t.register,
      _Step.verify => t.verify,
      _Step.resend => t.resend,
      _Step.recovery => t.recovery,
      _Step.reset => t.reset,
    };
    final reason = ref.read(sessionProvider).failure;
    final info = switch (notice) {
      _Notice.mail => t.checkMail,
      _Notice.verified => t.verified,
      _Notice.reset => t.passwordChanged,
      null =>
        welcome && ref.read(sessionProvider).deletionAccepted
            ? t.deleteAccepted
            : welcome && reason != null
            ? switch (reason) {
                Failure.unauthorized => t.expired,
                Failure.storage => t.storageError,
                _ => t.localOnly,
              }
            : null,
    };
    void back() => move(switch (step) {
      _Step.register => _Step.language,
      _Step.resend => _Step.verify,
      _Step.reset || _Step.verify || _Step.recovery => _Step.login,
      _ => _Step.welcome,
    });
    Widget jump(String label, _Step next) => TextButton(
      onPressed: busy ? null : () => move(next),
      child: Text(label, textAlign: TextAlign.center),
    );
    const gap = SizedBox(height: Space.lg);
    return PopScope<void>(
      canPop: welcome,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop && !busy && !welcome) back();
      },
      child: Scaffold(
        body: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              key: ValueKey(step),
              padding: const EdgeInsets.all(Space.xl),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 460),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        if (!welcome)
                          IconButton(
                            onPressed: busy ? null : back,
                            tooltip: MaterialLocalizations.of(context)
                                .backButtonTooltip,
                            icon: const Icon(Icons.arrow_back_rounded),
                          ),
                        const TrailMark(),
                        Expanded(
                          child: Align(
                            alignment: Alignment.centerRight,
                            child: TextButton(
                              onPressed: busy
                                  ? null
                                  : () => ref
                                        .read(localeProvider.notifier)
                                        .toggle(locale),
                              child: Text(t.otherLanguage),
                            ),
                          ),
                        ),
                      ],
                    ),
                    gap,
                    if (welcome) ...[
                      const ClipRRect(
                        borderRadius: BorderRadius.all(Radius.circular(24)),
                        child: CustomPaint(
                          painter: LakeScene(),
                          child: SizedBox(height: 180),
                        ),
                      ),
                      gap,
                    ],
                    Semantics(
                      header: true,
                      child: Text(
                        heading,
                        style: theme.textTheme.headlineLarge,
                      ),
                    ),
                    gap,
                    if (info != null) ...[
                      Semantics(liveRegion: true, child: Text(info)),
                      gap,
                    ],
                    if (welcome) ...[
                      Text(t.intro),
                      gap,
                      ActionButton(
                        t.begin,
                        onPressed: () => move(_Step.language),
                      ),
                      jump(t.login, _Step.login),
                      TextButton(
                        onPressed: () => context.go('/study'),
                        child: Text(t.guestStudy),
                      ),
                      TextButton(
                        onPressed: () => context.go('/test'),
                        child: Text(t.guestPractice),
                      ),
                      gap,
                      TextButton(
                        onPressed: () => context.go('/study?guide=index'),
                        child: Text(t.journey),
                      ),
                      TextButton(
                        onPressed: () => context.go('/profile?view=info'),
                        child: Text(t.legalTitle),
                      ),
                      Text(t.disclaimer, style: theme.textTheme.bodySmall),
                    ] else if (step == _Step.language) ...[
                      Text(t.intro),
                      gap,
                      Panel(
                        child: Column(
                          children: [
                            for (final code in ['en', 'fr'])
                              ListTile(
                                title: Text(
                                  code == 'en' ? t.english : t.french,
                                ),
                                selected: locale.languageCode == code,
                                trailing: locale.languageCode == code
                                    ? const Icon(Icons.check_circle)
                                    : null,
                                onTap: () {
                                  if (locale.languageCode != code) {
                                    ref
                                        .read(localeProvider.notifier)
                                        .toggle(locale);
                                  }
                                },
                              ),
                          ],
                        ),
                      ),
                      gap,
                      ActionButton(
                        t.register,
                        onPressed: () => move(_Step.register),
                      ),
                      jump(t.login, _Step.login),
                    ] else ...[
                      Form(
                        key: form,
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            if (step == _Step.resend) ...[
                              Text(t.resendHint),
                              gap,
                            ],
                            if (needsEmail) ...[
                              TextFormField(
                                controller: email,
                                enabled: !busy,
                                autocorrect: false,
                                keyboardType: TextInputType.emailAddress,
                                decoration: InputDecoration(
                                  labelText: t.email,
                                  errorMaxLines: 5,
                                ),
                                validator: (v) =>
                                    RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
                                        .hasMatch(v!.trim())
                                    ? null
                                    : t.badEmail,
                              ),
                              gap,
                            ],
                            if (needsLink) ...[
                              Text(t.linkHint),
                              gap,
                              TextFormField(
                                controller: link,
                                enabled: !busy,
                                obscureText: true,
                                autocorrect: false,
                                enableSuggestions: false,
                                decoration: InputDecoration(
                                  labelText: t.link,
                                  errorMaxLines: 6,
                                ),
                                validator: (_) =>
                                    token() == null ? t.badLink : null,
                              ),
                              gap,
                            ],
                            if (needsPassword) ...[
                              if (step != _Step.login) ...[
                                Text(t.badPassword),
                                gap,
                              ],
                              TextFormField(
                                controller: password,
                                enabled: !busy,
                                obscureText: !visible,
                                autocorrect: false,
                                enableSuggestions: false,
                                decoration: InputDecoration(
                                  labelText: step == _Step.reset
                                      ? t.newPassword
                                      : t.password,
                                  errorMaxLines: 5,
                                  suffixIcon: IconButton(
                                    tooltip: visible
                                        ? t.hidePassword
                                        : t.showPassword,
                                    onPressed: () =>
                                        setState(() => visible = !visible),
                                    icon: Icon(
                                      visible
                                          ? Icons.visibility_off
                                          : Icons.visibility,
                                    ),
                                  ),
                                ),
                                validator: (v) {
                                  final length = v!.runes.length;
                                  if (step == _Step.login) {
                                    return length > 0 && length <= 256
                                        ? null
                                        : t.requiredPassword;
                                  }
                                  return length >= 12 && length <= 256
                                      ? null
                                      : t.badPassword;
                                },
                              ),
                              gap,
                            ],
                            if (error != null) ...[
                              Semantics(
                                liveRegion: true,
                                child: Text(
                                  error == Failure.unauthorized
                                      ? (needsLink ? t.badLink : t.badLogin)
                                      : _message(t, error!),
                                  style: TextStyle(
                                    color: theme.colorScheme.error,
                                  ),
                                ),
                              ),
                              gap,
                            ],
                            if (busy)
                              Center(child: LoadingState(t.start))
                            else
                              ActionButton(heading, onPressed: submit),
                          ],
                        ),
                      ),
                      if (step == _Step.login) ...[
                        jump(t.forgot, _Step.recovery),
                        jump(t.verify, _Step.verify),
                        jump(t.register, _Step.language),
                      ] else
                        jump(t.login, _Step.login),
                      if (step == _Step.verify) jump(t.resend, _Step.resend),
                      if (step == _Step.recovery) jump(t.reset, _Step.reset),
                      if (step == _Step.reset) jump(t.recovery, _Step.recovery),
                    ],
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
