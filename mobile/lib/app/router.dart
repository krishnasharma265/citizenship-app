import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../design/components.dart';
import '../features/auth/access.dart';
import '../features/auth/session.dart';
import '../features/exam/screen.dart';
import '../features/learning/study.dart';
import '../features/guidance/screen.dart';
import '../features/home/home.dart';
import '../features/practice/practice.dart';
import '../features/progress/screen.dart';
import '../features/profile/preferences.dart';
import '../features/shell/app_shell.dart';
import '../l10n/strings.dart';
import 'destination.dart';
import 'providers.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final session = ref.watch(sessionProvider);
  final router = GoRouter(
    refreshListenable: session,
    redirect: (context, state) {
      final path = state.uri.path;
      final target = switch (session.state) {
        SessionState.active =>
          path == '/welcome' || path == '/session' ? '/' : null,
        SessionState.signedOut =>
          path == '/study' ||
                  (path == '/profile' &&
                      state.uri.queryParameters['view'] == 'info') ||
                  (path == '/test' &&
                      state.uri.queryParameters['mode'] != 'mock')
              ? null
              : '/welcome',
        _ => '/session',
      };
      return target == path ? null : target;
    },
    routes: [
      GoRoute(path: '/session', builder: (_, _) => SessionGate(session)),
      GoRoute(path: '/welcome', builder: (_, _) => const Access()),
      for (final d in Destination.values)
        GoRoute(
          path: d.path,
          pageBuilder: (context, state) => NoTransitionPage<void>(
            key: state.pageKey,
            child: Builder(
              builder: (context) => PopScope<void>(
                canPop: d == Destination.home,
                onPopInvokedWithResult: (didPop, _) {
                  if (!didPop && d != Destination.home) {
                    context.go(
                      d == Destination.study
                          ? studyBack(state.uri)
                          : d == Destination.profile &&
                                state.uri.queryParameters.containsKey('view')
                          ? '/profile'
                          : '/',
                    );
                  }
                },
                child:
                    d == Destination.test &&
                        state.uri.queryParameters['mode'] == 'mock'
                    ? const ExamScreen()
                    : AppShell(
                        key: ValueKey(state.uri),
                        current: d,
                        child: _page(d, state.uri),
                      ),
              ),
            ),
          ),
        ),
    ],
    errorBuilder: (context, state) {
      final t = Strings.of(context)!;
      return Scaffold(
        body: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              child: ErrorState(
                t.missing,
                action: ActionButton(
                  t.backHome,
                  onPressed: () => context.go('/'),
                ),
              ),
            ),
          ),
        ),
      );
    },
  );
  ref.onDispose(router.dispose);
  return router;
});

Widget _page(Destination d, Uri uri) => switch (d) {
  Destination.home => const Home(),
  Destination.profile => Preferences(uri.queryParameters['view']),
  Destination.study =>
    uri.queryParameters.containsKey('guide') ? Journey(uri) : Study(uri),
  Destination.test => const PracticePage(),
  Destination.progress => const ProgressScreen(),
};
