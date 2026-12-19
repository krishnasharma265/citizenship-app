import 'package:citizenpath/features/learning/state.dart';
import 'package:citizenpath/app/application.dart';
import 'package:citizenpath/app/providers.dart';
import 'package:citizenpath/features/exam/controller.dart';
import 'package:citizenpath/features/exam/repository.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'auth_fixture.dart';
import 'exam_fixture.dart';

void main() {
  late IdentityServer server;
  late ExamFixture api;
  late MemoryStore storage;
  Duration clock = Duration.zero;
  setUp(() {
    server = IdentityServer();
    api = server.exams;
    storage = MemoryStore('a' * 64);
    clock = Duration.zero;
  });
  Future<void> tap(WidgetTester tester, String text) async {
    final found = find.text(text).last;
    await tester.ensureVisible(found);
    await tester.pumpAndSettle();
    await tester.tap(found);
    await tester.pumpAndSettle();
  }

  Future<void> launch(WidgetTester tester) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 844);
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          examClockProvider.overrideWithValue(() => clock),
          tokenStoreProvider.overrideWithValue(storage),
          clientProvider.overrideWithValue(server.client()),
        ],
        child: const CitizenPath(),
      ),
    );
    await tester.pumpAndSettle();
    await tap(tester, 'Test');
    await tap(tester, 'Mock exam');
  }

  Future<void> start(WidgetTester tester) async {
    await launch(tester);
    await tap(tester, 'Exam instructions');
    await tap(tester, 'Start timed exam');
  }

  Future<void> confirm(WidgetTester tester) async {
    await tap(tester, 'Review answers');
    await tap(tester, 'Submit exam');
  }

  ExamController controller(WidgetTester tester) => ProviderScope.containerOf(
    tester.element(find.byType(Scaffold)),
    listen: false,
  ).read(examProvider);
  final mockPath = '/api/v1/attempts';
  testWidgets(
    'dynamic rules, changes, flags, navigation, confirmation, review and progress',
    (tester) async {
      await launch(tester);
      expect(find.text('2 questions · 01:30 (min:sec)'), findsOneWidget);
      await tap(tester, 'Exam instructions');
      expect(
        find.textContaining('Correct answers required: 1'),
        findsOneWidget,
      );
      await tap(tester, 'Start timed exam');
      expect(find.text('01:23'), findsOneWidget);
      expect(find.text('Authorized explanation'), findsNothing);
      await tap(tester, 'Alpha');
      expect(find.text('Saved on server'), findsOneWidget);
      await tap(tester, 'Beta');
      final writes = server.calls.where((c) => c.method == 'PUT').toList();
      expect(writes.map((c) => c.headers['If-Match']), ['"1"', '"2"']);
      expect(writes.last.data, {'revision': 'item-1', 'choice': 'b'});
      expect(writes.last.headers['Origin'], 'https://app.example.org');
      expect(writes.last.headers['X-CSRF-Token'], 'c' * 48);
      expect(api.answers[1], 'b');
      await tap(tester, 'Mark for review');
      await tap(tester, 'Next question');
      expect(find.text('True or false'), findsOneWidget);
      await tap(tester, 'Review answers');
      expect(find.text('Answered · Marked for review'), findsOneWidget);
      expect(find.text('Unanswered'), findsOneWidget);
      await tap(tester, 'Question 1 of 2');
      await confirm(tester);
      expect(find.text('Submit saved answers?'), findsOneWidget);
      expect(api.complete, isFalse);
      await tap(tester, 'Back to review');
      await tap(tester, 'Submit exam');
      final c = controller(tester);
      final scope = ProviderScope.containerOf(
        tester.element(find.byType(Scaffold)),
        listen: false,
      );
      final revision = scope.read(progressRevisionProvider);
      final first = c.finish();
      await c.finish();
      await tester.pumpAndSettle();
      await first;
      expect(scope.read(progressRevisionProvider), isNot(same(revision)));
      expect(
        server.calls.where((r) => r.path.endsWith('/submit')),
        hasLength(1),
      );
      expect(server.calls.last.headers['If-Match'], '"3"');
      expect(find.text('Target reached'), findsOneWidget);
      expect(find.text('1 / 2'), findsOneWidget);
      await tap(tester, 'Question 1 of 2');
      expect(find.text('Authorized explanation'), findsOneWidget);
      expect(find.text('Test citation'), findsOneWidget);
      await tap(tester, 'Return to exam home');
      expect(find.textContaining('Target reached'), findsOneWidget);
      await tester.tap(find.byTooltip('Return home'));
      await tester.pumpAndSettle();
      expect(
        server.calls.where((r) => r.path.endsWith('/me/progress')),
        hasLength(2),
      );
    },
  );

  testWidgets('uncertain creation retains a single key and language', (
    tester,
  ) async {
    api.loseCreation = true;
    await launch(tester);
    await tap(tester, 'Exam instructions');
    await tap(tester, 'French');
    await tap(tester, 'Start timed exam');
    await tap(tester, 'Try again');
    expect(find.text('Choix de test'), findsOneWidget);
    final created = server.calls.where(
      (r) => r.path == mockPath && r.method == 'POST',
    );
    expect(created, hasLength(2));
    expect(created.first.headers['Idempotency-Key'], isNotNull);
    expect(
      created.first.headers['Idempotency-Key'],
      created.last.headers['Idempotency-Key'],
    );
    expect(created.last.data, {'locale': 'fr'});
  });

  testWidgets(
    'timer uses server offset, warns, locks at zero and finalizes once',
    (tester) async {
      await start(tester);
      clock = const Duration(seconds: 78);
      await tester.pump(const Duration(seconds: 1));
      expect(find.text('00:05'), findsOneWidget);
      expect(find.bySemanticsLabel('Time is running low'), findsWidgets);
      api.elapsed = 90;
      clock = const Duration(seconds: 83);
      final c = controller(tester);
      await c.choose('a');
      expect(api.answers, isEmpty);
      await tester.pump(const Duration(seconds: 1));
      await tester.pumpAndSettle();
      expect(find.text('Finalized at the time limit'), findsOneWidget);
      expect(
        server.calls
            .singleWhere((r) => r.path.endsWith('/submit'))
            .queryParameters['timeout_only'],
        true,
      );
    },
  );

  testWidgets(
    'offline expiry retries after reconnection and never saves an unsynced choice',
    (tester) async {
      await start(tester);
      server.offline = true;
      await tap(tester, 'Alpha');
      expect(find.textContaining('Save unconfirmed'), findsOneWidget);
      expect(find.text('Saved on server'), findsNothing);
      api.elapsed = 100;
      clock = const Duration(seconds: 95);
      await tester.pump(const Duration(seconds: 1));
      await tester.pumpAndSettle();
      expect(find.textContaining('Time is up'), findsOneWidget);
      expect(find.text('Alpha'), findsNothing);
      server.offline = false;
      clock += const Duration(seconds: 15);
      await tester.pump(const Duration(seconds: 1));
      await tester.pumpAndSettle();
      expect(api.answers, isEmpty);
      expect(find.text('Finalized at the time limit'), findsOneWidget);
    },
  );

  testWidgets(
    'lost save reconciles by GET, stale update never overwrites another writer',
    (tester) async {
      await start(tester);
      api.loseSave = true;
      await tap(tester, 'Alpha');
      expect(api.answers[1], 'a');
      expect(server.calls.last.method, 'GET');
      api.version++;
      await tap(tester, 'Beta');
      expect(find.textContaining('change was not saved'), findsOneWidget);
      expect(api.answers[1], 'a');
      expect(server.calls.where((r) => r.method == 'PUT'), hasLength(2));
      await confirm(tester);
      api.version++;
      await tap(tester, 'Submit exam');
      expect(api.complete, isFalse);
      expect(find.textContaining('changed elsewhere'), findsOneWidget);
    },
  );

  testWidgets(
    'resumption restores server answers after process recreation and background',
    (tester) async {
      api.exists = true;
      api.answers[1] = 'a';
      await launch(tester);
      await tap(tester, 'Resume exam');
      expect(find.text('Saved on server'), findsOneWidget);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      api.elapsed = 73;
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await tester.pumpAndSettle();
      expect(find.text('00:17'), findsOneWidget);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      api.elapsed = 95;
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await tester.pumpAndSettle();
      expect(find.text('Finalized at the time limit'), findsOneWidget);
    },
  );

  testWidgets('withdrawn set hides questions and invalidates without a score', (
    tester,
  ) async {
    api.exists = true;
    api.withdrawn = true;
    await launch(tester);
    await tap(tester, 'Resume exam');
    expect(find.text('Sample question'), findsNothing);
    await tap(tester, 'Check attempt');
    expect(find.text('Exam invalidated'), findsOneWidget);
    expect(find.text('Target reached'), findsNothing);
  });
  testWidgets(
    'server-completed attempt recovers after lost submission with review withheld',
    (tester) async {
      await start(tester);
      await confirm(tester);
      api.loseSubmit = true;
      api.hidden = true;
      await tap(tester, 'Submit exam');
      await tap(tester, 'Check saved answers');
      expect(find.text('Exam result'), findsOneWidget);
      expect(
        find.textContaining('Detailed review is unavailable'),
        findsOneWidget,
      );
      expect(find.text('Authorized explanation'), findsNothing);
      expect(
        server.calls.where((r) => r.path.endsWith('/submit')),
        hasLength(1),
      );
    },
  );
  testWidgets('authentication expiry removes private attempt', (tester) async {
    await start(tester);
    server.revoked = true;
    await tap(tester, 'Alpha');
    expect(storage.secret, isNull);
    expect(find.text('Sample question'), findsNothing);
    expect(find.textContaining('session ended'), findsOneWidget);
  });
  testWidgets('insufficient mock inventory never falls back to practice', (
    tester,
  ) async {
    api.shortage = true;
    await start(tester);
    expect(find.textContaining('approved question set'), findsOneWidget);
    expect(
      server.calls.any((c) => c.path.contains('practice/sessions')),
      isFalse,
    );
  });
  testWidgets('French dark mode, large text, labelled navigation and answers', (
    tester,
  ) async {
    await launch(tester);
    await tap(tester, 'FR');
    await tap(tester, 'Consignes de l’examen');
    await tap(tester, 'Commencer l’examen chronométré');
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    tester.view.physicalSize = const Size(320, 568);
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    await tester.pumpAndSettle();
    expect(find.text('Choix de test'), findsOneWidget);
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await tap(tester, 'Alpha');
    await tap(tester, 'Question suivante');
    expect(find.text('Énoncé de test'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
  test('in-progress parsing ignores unexpected grading fields', () {
    final view = api.view()
      ..['review'] = [
        {'answer': 'secret'},
      ]
      ..['result'] = {'score': 100};
    final parsed = parseAttempt(view);
    expect(parsed.review, isEmpty);
    expect(parsed.result, isNull);
  });
}
