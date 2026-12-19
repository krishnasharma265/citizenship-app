import '../test/auth_fixture.dart';

import 'package:citizenpath/app/application.dart';
import 'package:citizenpath/app/providers.dart';
import 'package:citizenpath/core/config/app_config.dart';
import 'package:citizenpath/design/components.dart';
import 'package:citizenpath/design/theme.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> start(
  WidgetTester tester, {
  Size size = const Size(412, 890),
  double scale = 1,
  String environment = 'testing',
  String language = 'en',
}) async {
  tester.view.devicePixelRatio = 1;
  tester.view.physicalSize = size;
  tester.platformDispatcher.textScaleFactorTestValue = scale;
  tester.platformDispatcher.localesTestValue = [Locale(language)];
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAllTestValues);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        tokenStoreProvider.overrideWithValue(MemoryStore('a' * 64)),
        clientProvider.overrideWithValue(IdentityServer().client()),
        configProvider.overrideWithValue(
          AppConfig.parse(environment: environment),
        ),
      ],
      child: const CitizenPath(),
    ),
  );
  expect(find.byType(LoadingState), findsOneWidget);
  await tester.pumpAndSettle();
  expect(tester.takeException(), isNull);
}

void main() {
  testWidgets(
    'invalid configuration displays localized failure instead of routes',
    (tester) async {
      await tester.pumpWidget(
        ProviderScope(
          overrides: [configProvider.overrideWithValue(null)],
          child: const CitizenPath(),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byType(ErrorState), findsOneWidget);
      expect(find.text('Explore'), findsNothing);
    },
  );
  testWidgets('navigate every destination and return home', (tester) async {
    await start(tester);
    expect(find.text('Your toolkit'), findsOneWidget);
    await tester.tap(find.text('Explore'));
    await tester.pumpAndSettle();
    expect(find.byType(EmptyState), findsOneWidget);
    for (final name in ['Test', 'Progress', 'Profile', 'Home']) {
      await tester.tap(find.text(name).last);
      await tester.pumpAndSettle();
      if (name == 'Profile') {
        expect(find.text('Check backend connection'), findsNothing);
        expect(find.text('Français'), findsOneWidget);
      }
      expect(tester.takeException(), isNull);
    }
    expect(find.text('Your toolkit'), findsOneWidget);
  });
  testWidgets('preferences preserve route and localize labels', (tester) async {
    await start(tester, environment: 'development');
    await tester.tap(find.text('Profile'));
    await tester.pumpAndSettle();
    expect(find.text('Check backend connection'), findsOneWidget);
    await tester.tap(find.byTooltip('Use dark theme'));
    await tester.pumpAndSettle();
    expect(
      Theme.of(tester.element(find.byType(Scaffold))).brightness,
      Brightness.dark,
    );
    await tester.tap(find.text('FR'));
    await tester.pumpAndSettle();
    expect(find.text('Accueil'), findsOneWidget);
    expect(find.text('Vérifier la connexion au serveur'), findsOneWidget);
  });
  for (final size in [
    const Size(320, 568),
    const Size(844, 390),
    const Size(1024, 900),
  ]) {
    testWidgets('French, large text at $size', (tester) async {
      await start(tester, size: size, scale: 2, language: 'fr');
      expect(find.text('Vos outils'), findsOneWidget);
      await tester.drag(find.byType(ListView).last, const Offset(0, -600));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    });
  }
  testWidgets('accessibility names and Android tap targets', (tester) async {
    await start(tester);
    expect(find.bySemanticsLabel('Home'), findsWidgets);
    expect(find.bySemanticsLabel('Switch to French'), findsWidgets);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(iOSTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
  });
  testWidgets('field, error and retry controls', (tester) async {
    final controller = TextEditingController();
    addTearDown(controller.dispose);
    var retried = false;
    await tester.pumpWidget(
      MaterialApp(
        theme: citizenTheme(Brightness.dark),
        home: Scaffold(
          body: Panel(
            child: Column(
              children: [
                InputField(label: 'Name', controller: controller),
                ErrorState(
                  'Error',
                  action: ActionButton(
                    'Retry',
                    onPressed: () {
                      retried = true;
                    },
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
    await tester.enterText(find.byType(TextField), 'Example');
    expect(controller.text, 'Example');
    await tester.tap(find.text('Retry'));
    expect(retried, isTrue);
  });
}
