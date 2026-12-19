import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import 'theme.dart';

/// A folded trail through two peaks. This mark is decorative beside the wordmark.
class TrailMark extends StatelessWidget {
  const TrailMark({this.size = 36, super.key});
  final double size;
  @override
  Widget build(BuildContext context) => CustomPaint(
    size: Size.square(size),
    painter: _Mark(Theme.of(context).colorScheme.primary),
  );
}

class _Mark extends CustomPainter {
  const _Mark(this.pine);
  final Color pine;
  @override
  void paint(Canvas c, Size s) {
    c.scale(s.width / 40);
    c.drawCircle(const Offset(29, 9), 6, Paint()..color = Palette.maple);
    c.drawPath(
      Path()
        ..moveTo(0, 33)
        ..lineTo(15, 5)
        ..lineTo(23, 20)
        ..lineTo(18, 24)
        ..lineTo(15, 18)
        ..lineTo(7, 33)
        ..close(),
      Paint()..color = pine,
    );
    c.drawPath(
      Path()
        ..moveTo(11, 33)
        ..lineTo(29, 17)
        ..lineTo(39, 33)
        ..lineTo(31, 33)
        ..lineTo(27, 27)
        ..lineTo(21, 33)
        ..close(),
      Paint()..color = pine,
    );
  }

  @override
  bool shouldRepaint(_Mark old) => old.pine != pine;
}

/// Original vector landscape. Keep the silhouette framed on the trailing edge.
class LakeScene extends CustomPainter {
  const LakeScene();
  @override
  void paint(Canvas c, Size size) {
    final box = Offset.zero & size;
    c.clipRect(box);
    c.drawRect(
      box,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [Color(0xff8fc4c5), Color(0xffffe8c0), Color(0xff467e82)],
          stops: [0, .48, 1],
        ).createShader(box),
    );
    c.save();
    final scale = math.min(size.width / 350, size.height / 245);
    c.translate(size.width - 350 * scale, size.height - 245 * scale);
    c.scale(scale);
    final p = Paint();
    void polygon(int color, List<double> points) {
      final path = Path()..moveTo(points.first, points[1]);
      for (int i = 2; i < points.length; i += 2) {
        path.lineTo(points[i], points[i + 1]);
      }
      c.drawPath(path..close(), p..color = Color(color));
    }

    c.drawCircle(const Offset(263, 66), 47, p..color = const Color(0x24fff6cc));
    c.drawCircle(const Offset(263, 66), 36, p..color = const Color(0xffffdf9c));
    polygon(0xacedf1de, [166, 45, 209, 42, 231, 45, 276, 48, 207, 48]);
    polygon(0x85fff7e1, [280, 62, 337, 57, 390, 62]);
    for (final bird in [
      const Offset(201, 28),
      const Offset(214, 22),
      const Offset(225, 33),
    ]) {
      c.save();
      c.translate(bird.dx, bird.dy);
      polygon(0xff22444b, [-5, -2, 0, 0, 6, -3, 0, 2]);
      c.restore();
    }
    polygon(0xff7297a0, [
      -450,
      149,
      93,
      99,
      134,
      119,
      180,
      66,
      220,
      104,
      242,
      88,
      299,
      126,
      359,
      80,
      360,
      169,
      -450,
      169,
    ]);
    polygon(0xffd6e3d9, [
      147,
      104,
      180,
      66,
      220,
      104,
      189,
      87,
      187,
      93,
      177,
      82,
      168,
      98,
      165,
      93,
    ]);
    polygon(0xff385c70, [
      160,
      156,
      216,
      106,
      228,
      109,
      292,
      45,
      322,
      81,
      333,
      75,
      377,
      110,
      377,
      171,
      160,
      171,
    ]);
    polygon(0xff698c9b, [
      292,
      45,
      278,
      91,
      292,
      88,
      254,
      141,
      188,
      141,
      228,
      107,
    ]);
    polygon(0xfff6f4dd, [
      230,
      106,
      292,
      45,
      322,
      81,
      300,
      68,
      299,
      75,
      288,
      62,
      282,
      76,
      273,
      77,
      268,
      88,
      261,
      85,
      251,
      99,
      250,
      92,
    ]);
    polygon(0xffa5c3cb, [292, 45, 322, 81, 301, 70, 302, 79, 291, 64, 286, 66]);
    polygon(0xffbfd6d0, [322, 81, 333, 75, 360, 97, 336, 84, 330, 90]);
    polygon(0xff284f5b, [
      185,
      155,
      251,
      121,
      273,
      124,
      317,
      91,
      324,
      94,
      355,
      80,
      355,
      166,
    ]);
    polygon(0xff407377, [
      -500,
      162,
      148,
      114,
      182,
      117,
      232,
      150,
      350,
      161,
      350,
      174,
      -500,
      174,
    ]);
    c.drawRect(
      const Rect.fromLTRB(-500, 158, 355, 252),
      p
        ..shader = const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [Color(0xff97c9bd), Color(0xff367b80), Color(0xff1b4d5c)],
        ).createShader(const Rect.fromLTRB(0, 158, 350, 245)),
    );
    p.shader = null;
    final r = math.Random(7);
    for (int i = 0; i < 50; i++) {
      final y = 160 + r.nextDouble() * 78;
      final x = 204 + r.nextDouble() * 146;
      c.drawRect(
        Rect.fromLTWH(x, y, 3 + r.nextDouble() * 25, .5 + r.nextDouble()),
        p..color = const Color(0x44e1f2ce),
      );
    }
    void pine(double x, double y, double h, int color) {
      c.save();
      c.translate(x, y);
      c.scale(h / 60);
      polygon(color, [
        -1,
        0,
        -1,
        -5,
        -12,
        -4,
        -6,
        -15,
        -10,
        -14,
        -4,
        -26,
        -8,
        -24,
        -4,
        -37,
        -6,
        -35,
        0,
        -60,
        6,
        -35,
        4,
        -37,
        9,
        -22,
        5,
        -24,
        11,
        -12,
        7,
        -14,
        13,
        -4,
        1,
        -5,
        1,
        0,
      ]);
      c.restore();
    }

    for (int i = 0; i < 64; i++) {
      final x = 240 + i * 2.0;
      pine(x, 161, 4 + (x - 240) * (.1 + r.nextDouble() * .29), 0xff133f46);
    }
    polygon(0xff123f45, [229, 162, 354, 154, 356, 168]);
    polygon(0xff0c3539, [-500, 147, 89, 130, 218, 174, -500, 176]);
    for (int i = 0; i < 65; i++) {
      final x = 10 + i * 3.0;
      pine(x, 171, 9 + (208 - x) * (.15 + r.nextDouble() * .53), 0xff103d41);
    }
    polygon(0xff0b343a, [350, 197, 327, 202, 300, 228, 231, 247, 370, 251]);
    for (int i = 0; i < 14; i++) {
      final x = 308 + i * 4.0;
      pine(
        x,
        227 - (x - 308) * .36,
        20 + r.nextDouble() * (x - 292) * 1.7,
        0xff0b343a,
      );
    }
    pine(341, 211, 135, 0xff092e35);
    // A small vermilion canoe and its broken reflection.
    polygon(0x66203537, [217, 210, 281, 210, 229, 213]);
    polygon(0xfff5704a, [
      215,
      200,
      225,
      203,
      266,
      203,
      276,
      200,
      268,
      207,
      262,
      209,
      230,
      209,
      222,
      207,
    ]);
    polygon(0xffb83c2d, [221, 206, 269, 206, 262, 209, 230, 209]);
    polygon(0xffffdc99, [235, 211, 260, 211, 251, 212]);
    c.restore();
    c.drawRect(
      box,
      Paint()
        ..shader = const LinearGradient(
          colors: [Color(0xff082f34), Color(0xf2103c40), Color(0x00103c40)],
          stops: [0, .32, .76],
        ).createShader(box),
    );
  }

  @override
  bool shouldRepaint(LakeScene oldDelegate) => false;
}
