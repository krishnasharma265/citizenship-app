import '../../core/network/client.dart';
import '../auth/session.dart';

typedef Json = Map<String, dynamic>;
typedef Pin = ({String key, int revision});
typedef Section = ({Pin pin, String title});
typedef Reading = ({
  Section item,
  String id,
  String body,
  List<Citation> references,
  DateTime expires,
});
typedef Citation = ({
  String title,
  String authority,
  String locator,
  String url,
});
typedef Count = ({int completed, int total, num? percent});
typedef Activity = ({DateTime date, int events, int lessons});
typedef WeakArea = ({String key, bool mock, num accuracy});
typedef Dashboard = ({
  Count overall,
  int streak,
  List<Activity> days,
  List<WeakArea> weak,
});

enum Level { chapter, topic, lesson, concept }

typedef Catalogue = ({Level level, String locale, String? parent});
typedef Detail = ({String locale, Pin lesson, String topic});

abstract interface class LearningRepository {
  Future<List<Section>> list(Catalogue request);
  Future<Reading> read(Detail request);
  Future<Dashboard> dashboard();
  Future<Map<String, Count>> counts(Level level);
  Future<void> complete(String id);
}

Pin _pin(Json row) =>
    (key: row['key'] as String, revision: row['revision'] as int);
Count parseCount(Json row) => (
  completed: row['completed'] as int,
  total: row['total'] as int,
  percent: row['percent'] as num?,
);
DateTime _date(String value) => DateTime.parse('${value}T00:00:00Z');

class ApiLearning implements LearningRepository {
  ApiLearning(this.api, this.session);
  final ApiClient api;
  final Session session;

  @override
  Future<List<Section>> list(Catalogue request) async {
    final items = <Section>[];
    final lessons = request.level == Level.lesson;
    while (true) {
      final page = await api.request(
        lessons ? 'lessons' : 'learning/${request.level.name}',
        query: {
          'locale': request.locale,
          'offset': items.length,
          if (request.parent != null)
            (lessons ? 'related' : 'parent'): request.parent,
        },
      ) as List;
      for (final row in page.cast<Json>()) {
        items.add((pin: _pin(row), title: row['title'] as String));
      }
      if (page.length < 50) return items;
    }
  }

  @override
  Future<Reading> read(Detail request) async {
    final row = await api.request(
      'lessons/${request.lesson.key}',
      query: {'locale': request.locale},
    ) as Json;
    if (_pin(row) != request.lesson || row['topic']['key'] != request.topic) {
      throw Failure.missing;
    }
    var expires = _date(row['review_due']);
    final pins = (row['sources'] as List).cast<Json>().map(_pin).toSet();
    if (pins.isEmpty) throw Failure.missing;
    final references = await Future.wait(
      pins.map((pin) async {
        final source = await api.request(
          'references/${pin.key}',
          query: {'revision': pin.revision, 'locale': request.locale},
        ) as Json;
        if (_pin(source) != pin) throw Failure.missing;
        for (final field in ['review_due', 'effective_until']) {
          if (source[field] != null) {
            final end = _date(source[field]);
            if (end.isBefore(expires)) expires = end;
          }
        }
        return (
          title: source['title'] as String,
          authority: source['authority'] as String,
          locator: source['locator'] as String,
          url: source['url'] as String,
        );
      }),
    );
    if (!expires.isAfter(DateTime.now())) throw Failure.missing;
    return (
      item: (pin: _pin(row), title: row['title'] as String),
      body: row['body'] as String,
      id: row['revision_id'] as String,
      references: references,
      expires: expires,
    );
  }

  Future<Json> _metric(String suffix, {int? limit, int offset = 0}) async =>
      await session.get(
        'me/progress$suffix',
        query: {'limit': ?limit, if (offset > 0) 'offset': offset},
      ) as Json;

  @override
  Future<Map<String, Count>> counts(Level level) async {
    final result = <String, Count>{};
    int? offset = 0;
    while (offset != null) {
      final page = await _metric('/${level.name}s', limit: 100, offset: offset);
      for (final row in (page['items'] as List).cast<Json>()) {
        if (row['current'] == true) {
          result[row['key']] = parseCount(row['lessons']);
        }
      }
      offset = page['next_offset'] as int?;
    }
    return result;
  }

  @override
  Future<Dashboard> dashboard() async {
    final data = await Future.wait([
      _metric(''),
      _metric('/streaks'),
      _metric('/activity', limit: 3),
      _metric('/weak-areas', limit: 10),
    ]);
    final days = [
      for (final row in (data[2]['items'] as List).cast<Json>())
        (
          date: _date(row['start']),
          events: row['activity'] as int,
          lessons: row['lesson_events'] as int,
        ),
    ];
    final weak = [
      for (final row in (data[3]['items'] as List).cast<Json>())
        if (row['current'] == true &&
            row['classification'] == 'low_observed_accuracy')
          (
            key: row['key'] as String,
            mock: row['source'] == 'mock',
            accuracy: row['accuracy'] as num,
          ),
    ];
    return (
      overall: parseCount(data.first['lessons']),
      streak: data[1]['current'] as int,
      days: days,
      weak: weak,
    );
  }

  @override
  Future<void> complete(String id) => session.complete(id);
}
