import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../../core/storage/display.dart';
import '../learning/repository.dart';

const _hosts = {
  'www.canada.ca',
  'laws-lois.justice.gc.ca',
  'ircc.canada.ca',
  'www.ircc.canada.ca',
};
Uri official(String value) {
  final uri = Uri.tryParse(value);
  if (uri == null ||
      !value.startsWith('https://') ||
      !_hosts.contains(uri.host) ||
      uri.authority != uri.host ||
      value.split(RegExp('[/?#]'))[2] != uri.host ||
      RegExp(r'[\s\\\x00-\x1f\x7f]').hasMatch(value)) {
    throw Failure.missing;
  }
  return uri;
}

final openOfficialProvider = Provider<Future<bool> Function(Uri)>(
  (ref) => (uri) async {
    final url = official(uri.toString());
    return await platformChannel.invokeMethod<bool>(
          'official',
          url.toString(),
        ) ??
        false;
  },
);

typedef GuideRequest = ({String locale, Pin pin});
typedef GuideStep = ({String instruction, List<String> checklist, Uri link});
typedef Guide = ({
  Section item,
  String disclaimer,
  List<GuideStep> steps,
  List<Citation> sources,
});

abstract interface class GuidanceRepository {
  Future<List<Section>> list(String locale);
  Future<Guide> read(GuideRequest request);
}

Pin _pin(Json j) => (key: j['key'] as String, revision: j['revision'] as int);
void _current(Json row) {
  final now = DateTime.now().toUtc();
  DateTime date(String key) => DateTime.parse('${row[key]}T00:00:00Z');
  if (!date('review_due').isAfter(now) ||
      row['effective_until'] != null && !date('effective_until').isAfter(now) ||
      row['effective_from'] != null && date('effective_from').isAfter(now)) {
    throw Failure.missing;
  }
}

class ApiGuidance implements GuidanceRepository {
  ApiGuidance(this.api);
  final ApiClient api;
  @override
  Future<List<Section>> list(String locale) async {
    final items = <Section>[];
    var offset = 0;
    while (true) {
      final rows = await api.request(
        'guidance',
        query: {'locale': locale, 'offset': offset},
      ) as List;
      for (final row in rows.cast<Json>()) {
        try {
          _current(row);
        } on Failure {
          continue;
        }
        items.add((pin: _pin(row), title: row['title'] as String));
      }
      if (rows.length < 50) return items;
      offset += rows.length;
    }
  }

  @override
  Future<Guide> read(GuideRequest request) async {
    final row = await api.request(
      'guidance/${request.pin.key}',
      query: {'locale': request.locale},
    ) as Json;
    if (_pin(row) != request.pin) throw Failure.missing;
    _current(row);
    final pins = (row['sources'] as List).cast<Json>().map(_pin).toSet();
    if (pins.isEmpty) throw Failure.missing;
    final sources = await Future.wait(
      pins.map((pin) async {
        final source = await api.request(
          'references/${pin.key}',
          query: {'locale': request.locale, 'revision': pin.revision},
        ) as Json;
        if (_pin(source) != pin) throw Failure.missing;
        _current(source);
        return (
          title: source['title'] as String,
          authority: source['authority'] as String,
          locator: source['locator'] as String,
          url: official(source['url'] as String).toString(),
        );
      }),
    );
    final steps = [
      for (final step in (row['steps'] as List).cast<Json>())
        (
          instruction: step['instruction'] as String,
          checklist: (step['checklist'] as List).cast<String>().toList(),
          link: official(step['handoff'] as String),
        ),
    ];
    if (steps.isEmpty || steps.any((s) => s.checklist.isEmpty)) {
      throw Failure.missing;
    }
    return (
      item: (pin: request.pin, title: row['title'] as String),
      disclaimer: row['disclaimer'] as String,
      steps: steps,
      sources: sources,
    );
  }
}

final guidanceRepositoryProvider = Provider<GuidanceRepository>(
  (ref) => ApiGuidance(ref.watch(clientProvider)),
);

// Publication windows use calendar dates. Recheck every UTC day, including
// dependencies whose deadlines are not exposed in the public projection.
void _untilMidnight(Ref ref) {
  final now = DateTime.now().toUtc();
  final timer = Timer(
    DateTime.utc(now.year, now.month, now.day + 1).difference(now),
    ref.invalidateSelf,
  );
  ref.onDispose(timer.cancel);
}

final guidesProvider = FutureProvider.autoDispose.family<List<Section>, String>(
  (ref, locale) {
    _untilMidnight(ref);
    return ref.watch(guidanceRepositoryProvider).list(locale);
  },
  retry: (_, _) => null,
);
final guideProvider = FutureProvider.autoDispose.family<Guide, GuideRequest>((
  ref,
  request,
) {
  _untilMidnight(ref);
  return ref.watch(guidanceRepositoryProvider).read(request);
}, retry: (_, _) => null);
