import '../test/auth_fixture.dart';

import 'dart:io';
import 'dart:ui' as ui;

import 'package:citizenpath/app/application.dart';
import 'package:citizenpath/app/providers.dart';
import 'package:citizenpath/core/config/app_config.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

/// Optional widget renders with local Roboto fonts, independent of a device SDK.
void main() {
  testWidgets('render the bilingual shell', (tester) async {
    final fonts = Directory(Platform.environment['PREVIEW_FONTS']!);
    final output = Directory('../docs/screenshots')
      ..createSync(recursive: true);
    await tester.runAsync(() async {
      final loader = FontLoader('Roboto');
      for (final file in fonts.listSync().whereType<File>()) {
        if (file.path.contains('Roboto-') && file.path.endsWith('.ttf')) {
          loader.addFont(
            Future.value(ByteData.sublistView(file.readAsBytesSync())),
          );
        }
      }
      await loader.load();
      final icons = FontLoader("MaterialIcons")
        ..addFont(rootBundle.load("fonts/MaterialIcons-Regular.otf"));
      await icons.load();
    });
    final server = IdentityServer();
    final key = GlobalKey();
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 844);
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      RepaintBoundary(
        key: key,
        child: ProviderScope(
          overrides: [
            tokenStoreProvider.overrideWithValue(MemoryStore('a' * 64)),
            clientProvider.overrideWithValue(server.client()),
            configProvider.overrideWithValue(
              AppConfig.parse(environment: 'testing'),
            ),
          ],
          child: const CitizenPath(),
        ),
      ),
    );
    await tester.pumpAndSettle();

    Future<void> capture(String name) async {
      final target =
          key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      await tester.runAsync(() async {
        final image = await target.toImage(pixelRatio: 2);
        final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
        File('${output.path}/$name.png')
            .writeAsBytesSync(bytes!.buffer.asUint8List());
        image.dispose();
      });
    }

    await capture('dashboard-en');
    await tester.tap(find.byTooltip('Use dark theme'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('FR'));
    await tester.pumpAndSettle();
    await capture('dashboard-fr-dark');
    server.learning.empty = false;
    await tester.tap(find.text('Étude'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Actualiser'));
    await tester.pumpAndSettle();
    for (final label in [
      'Chapitre exemple',
      'Thème exemple',
      'Première leçon',
    ]) {
      await tester.tap(find.text(label));
      await tester.pumpAndSettle();
    }
    await capture('reader-fr-test');
  });
}
