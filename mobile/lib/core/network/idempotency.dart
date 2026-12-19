import 'dart:math';

// A key belongs to a particular submission, including any explicit retry.
String newRequestKey() {
  final random = Random.secure();
  final bytes = List.generate(16, (_) => random.nextInt(256));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  return [
    for (var i = 0; i < 16; i++) ...[
      if (const {4, 6, 8, 10}.contains(i)) '-',
      bytes[i].toRadixString(16).padLeft(2, '0'),
    ],
  ].join();
}
