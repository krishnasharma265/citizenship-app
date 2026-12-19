import 'dart:io';
import 'dart:ui' as ui;

import 'package:citizenpath/design/landscape.dart';
import 'package:citizenpath/design/theme.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

/// Regenerate native launcher assets from the same vector as the app header.
void main() {
  testWidgets('export opaque launch marks', (tester) async {
    final key = GlobalKey();
    await tester.pumpWidget(
      Center(
        child: RepaintBoundary(
          key: key,
          child: Theme(
            data: citizenTheme(Brightness.light),
            child: const ColoredBox(
              color: Palette.snow,
              child: SizedBox.square(
                dimension: 160,
                child: Center(child: TrailMark(size: 100)),
              ),
            ),
          ),
        ),
      ),
    );
    final boundary =
        key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
    final files = <String, int>{
      for (final entry in {
        'mdpi': 48,
        'hdpi': 72,
        'xhdpi': 96,
        'xxhdpi': 144,
        'xxxhdpi': 192,
      }.entries)
        'android/app/src/main/res/mipmap-${entry.key}/ic_launcher.png':
            entry.value,
    };
    final assets = Directory('ios/Runner/Assets.xcassets/AppIcon.appiconset');
    for (final file in assets.listSync().whereType<File>()) {
      final match = RegExp(r'Icon-App-([\d.]+)x[\d.]+@(\d)x.png$')
          .firstMatch(file.path);
      if (match != null) {
        files[file.path] = (double.parse(match[1]!) * int.parse(match[2]!))
            .round();
      }
    }
    await tester.runAsync(() async {
      for (final entry in files.entries) {
        final image = await boundary.toImage(pixelRatio: entry.value / 160);
        final data = await image.toByteData(format: ui.ImageByteFormat.png);
        File(entry.key).writeAsBytesSync(data!.buffer.asUint8List());
        image.dispose();
      }
    });
  });
}
