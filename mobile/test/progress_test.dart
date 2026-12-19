import 'package:citizenpath/app/application.dart';
import 'package:citizenpath/app/providers.dart';
import 'package:citizenpath/features/learning/state.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'auth_fixture.dart';

void main() {
  late IdentityServer server;
  late MemoryStore store;
  setUp(() {
    server = IdentityServer();
    server.learning.empty = false;
    store = MemoryStore('a' * 64);
  });
  Future<void> launch(WidgetTester tester, {bool guest = false}) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 844);
    addTearDown(tester.view.reset);
    if (guest) store.secret = null;
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          clientProvider.overrideWithValue(server.client()),
        ],
        child: const CitizenPath(),
      ),
    );
    await tester.pumpAndSettle();
  }

  Future<void> tap(WidgetTester tester, String label) async {
    final item = find.text(label).last;
    await tester.ensureVisible(item);
    await tester.pumpAndSettle();
    await tester.tap(item);
    await tester.pumpAndSettle();
  }

  Future<void> open(WidgetTester tester) async {
    await launch(tester);
    await tap(tester, 'Progress');
  }

  ProviderContainer scope(WidgetTester tester) => ProviderScope.containerOf(
    tester.element(find.byType(Scaffold)),
    listen: false,
  );

  testWidgets(
    'overview distinguishes observed zero, insufficient evidence and server targets',
    (tester) async {
      await open(tester);
      expect(find.text('Insufficient evidence'), findsOneWidget);
      expect(find.text('0%'), findsWidgets);
      expect(find.text('70%'), findsWidgets);
      expect(find.text('Longest streak · 9 days'), findsOneWidget);
      expect(
        find.textContaining('Record at least 20 practice answers.'),
        findsOneWidget,
      );
      server.progress.ready = true;
      await tester.tap(find.byTooltip('Refresh'));
      await tester.pumpAndSettle();
      expect(find.text('Study targets met'), findsOneWidget);
      expect(
        server.calls.where((c) => c.path.endsWith('/readiness')),
        hasLength(2),
      );
    },
  );

  testWidgets('empty history has no implied zero accuracy or missed prompts', (
    tester,
  ) async {
    server.progress.empty = true;
    await open(tester);
    expect(find.textContaining('No activity in'), findsOneWidget);
    expect(find.text('No answers recorded'), findsNWidgets(2));
    expect(find.text('0%'), findsNothing);
    await tap(tester, 'Missed questions');
    expect(find.textContaining('No missed practice'), findsOneWidget);
  });

  testWidgets(
    'chapter, concept, weak and topic drill-down to filtered practice and refresh',
    (tester) async {
      await open(tester);
      final container = scope(tester);
      final revision = container.read(progressRevisionProvider);
      await tap(tester, 'Chapters');
      expect(find.text('Example chapter'), findsOneWidget);
      expect(find.text('1 of 2 lessons complete'), findsOneWidget);
      await tap(tester, 'Concepts');
      expect(find.text('Example concept'), findsOneWidget);
      await tap(tester, 'Areas to review');
      expect(find.textContaining('Low observed accuracy'), findsOneWidget);
      expect(find.text('Mock accuracy'), findsNothing);
      await tap(tester, 'Topics');
      expect(find.text('Example topic'), findsOneWidget);
      await tap(tester, 'Practise this area');
      expect(find.text('Example topic'), findsOneWidget);
      await tester.enterText(find.byType(TextField), '2');
      await tap(tester, 'Start practice');
      expect(
        server.calls
            .singleWhere((r) => r.path.endsWith('/practice/sessions'))
            .data,
        {'topic': 'two', 'length': 2, 'locale': 'en'},
      );
      for (final label in [
        'A',
        'Submit answer',
        'Next question',
        'False',
        'Submit answer',
        'View summary',
      ]) {
        await tap(tester, label);
      }
      expect(container.read(progressRevisionProvider), isNot(same(revision)));
      server.progress.ready = true;
      await tap(tester, 'Progress');
      expect(find.text('Study targets met'), findsOneWidget);
    },
  );

  testWidgets(
    'inclusive dates flow through weekly chart and daily activity with spoken value',
    (tester) async {
      await open(tester);
      await tap(tester, 'Study period');
      Navigator.of(tester.element(find.byType(DateRangePickerDialog))).pop(
        DateTimeRange(start: DateTime(2025, 3, 8), end: DateTime(2025, 3, 10)),
      );
      await tester.pumpAndSettle();
      await tap(tester, 'Weekly trends');
      final query = server.calls.last.queryParameters;
      expect(query['start'], '2025-03-08');
      expect(query['end'], '2025-03-10');
      expect(query['timezone'], 'UTC');
      expect(find.text('70%'), findsOneWidget);
      await tester.ensureVisible(find.text('Mock accuracy'));
      await tester.pumpAndSettle();
      expect(
        tester.getSemantics(find.bySemanticsLabel('Mock accuracy')).value,
        '70%',
      );
      await tap(tester, 'Daily activity');
      expect(find.text('Activities: 19 · Lessons: 1'), findsOneWidget);
      await tap(tester, 'Last 90 days');
      expect(server.calls.last.queryParameters.containsKey('start'), isFalse);
    },
  );

  testWidgets(
    'missed review is practice-only, read-only, and resets choices on navigation',
    (tester) async {
      await open(tester);
      await tap(tester, 'Missed questions');
      expect(find.text('Recall 0'), findsOneWidget);
      expect(find.text('hidden'), findsNothing);
      final count = server.calls.length;
      await tap(tester, 'First');
      expect(server.calls.length, count);
      await tap(tester, 'Next question');
      expect(find.text('Recall 1'), findsOneWidget);
      await tap(tester, 'Previous question');
      expect(find.text('Recall 0'), findsOneWidget);
      expect(
        server.calls
            .skip(count)
            .every((r) => r.method == 'GET' && r.path.endsWith('/me/missed')),
        isTrue,
      );
    },
  );

  testWidgets(
    'offline report can retry and expired credentials remove learner metrics',
    (tester) async {
      await launch(tester);
      server.offline = true;
      await tap(tester, 'Progress');
      expect(find.textContaining('Could not reach'), findsOneWidget);
      server.offline = false;
      await tap(tester, 'Try again');
      expect(find.text('Exam readiness'), findsOneWidget);
      server.revoked = true;
      await tap(tester, 'Topics');
      expect(store.secret, isNull);
      expect(find.text('Your session ended. Sign in again.'), findsOneWidget);
      expect(find.text('Exam readiness'), findsNothing);
    },
  );

  testWidgets('logout while viewing private report and switch account', (
    tester,
  ) async {
    await open(tester);
    final session = scope(tester).read(sessionProvider);
    expect(find.text('70%'), findsWidgets);
    final logout = session.logout();
    await tester.pumpAndSettle();
    await logout;
    await tester.pumpAndSettle();
    expect(find.text('70%'), findsNothing);
    server.progress.empty = true;
    final login = session.login('next@example.org', 'fresh password');
    await tester.pumpAndSettle();
    await login;
    await tester.pumpAndSettle();
    await tap(tester, 'Progress');
    expect(find.text('70%'), findsNothing);
    expect(find.textContaining('No activity in'), findsOneWidget);
    expect(server.calls.last.headers['Authorization'], 'Bearer access2');
  });

  testWidgets('French dark mode enlarged type and localized prompts', (
    tester,
  ) async {
    await open(tester);
    await tester.tap(find.byTooltip('Use dark theme'));
    await tester.pumpAndSettle();
    await tap(tester, 'FR');
    await tester.pumpAndSettle();
    tester.view.physicalSize = const Size(320, 640);
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    await tester.pumpAndSettle();
    expect(find.text('Préparation à l’examen'), findsOneWidget);
    await tap(tester, 'Questions manquées');
    expect(server.calls.last.queryParameters['locale'], 'fr');
    expect(tester.takeException(), isNull);
  });
}
