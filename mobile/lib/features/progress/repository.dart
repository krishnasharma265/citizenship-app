import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../auth/session.dart';
import '../learning/repository.dart';
import '../learning/state.dart';

enum ViewKind {
  overview,
  chapters,
  topics,
  concepts,
  weak,
  trends,
  activity,
  missed,
}

const reportPageSize = 10;

typedef Window = ({String start, String end});
typedef Query = ({ViewKind view, Window? dates, int offset, String locale});
typedef Performance = ({
  int count,
  int correct,
  num? accuracy,
  String classification,
});
Performance performance(Json j) => (
  count: j['count'] as int,
  correct: j['correct'] as int,
  accuracy: j['accuracy'] as num?,
  classification: j['classification'] as String,
);
typedef Scores = ({Performance practice, Performance mock});
Scores scores(Json j) => (
  practice: performance(j['practice'] as Json),
  mock: performance(j['mock'] as Json),
);

sealed class Report {
  Report(Json j)
    : dates = (start: j['start'] as String, end: j['end'] as String),
      next = j['next_offset'] as int?;
  final Window dates;
  final int? next;
}

class Overview extends Report {
  Overview(super.j, Json streak, Json ready)
    : results = scores(j),
      lessons = parseCount(j['lessons'] as Json),
      lessonEvents = j['lesson_events'] as int,
      exams = Exams(j['examinations'] as Json),
      readiness = Readiness(ready),
      current = streak['current'] as int,
      longest = streak['longest'] as int,
      active = streak['active_days'] as int;
  final Scores results;
  final Count lessons;
  final Exams exams;
  final Readiness readiness;
  final int current, longest, active, lessonEvents;
}

class Exams {
  Exams(Json j)
    : completed = j['completed'] as int,
      passed = j['passed'] as int,
      rate = j['pass_rate'] as num?,
      average = j['average_percentage'] as num?;
  final int completed, passed;
  final num? rate, average;
}

class Readiness {
  Readiness(Json j)
    : status = j['status'] as String,
      reasons = (j['reasons'] as List).cast<String>(),
      count = j['practice_count'] as int,
      accuracy = j['practice_accuracy'] as num?,
      practiceTarget = j['practice_target'] as num,
      passes = j['recent_passes'] as int,
      mocks = j['recent_mocks'] as int,
      requiredPasses = j['required_recent_passes'] as int,
      covered = j['topics_covered'] as int,
      total = j['topics_total'] as int,
      coverage = j['coverage'] as num?,
      coverageTarget = j['coverage_target'] as num;
  final String status;
  final List<String> reasons;
  final int count, passes, mocks, requiredPasses, covered, total;
  final num? accuracy, coverage;
  final num practiceTarget, coverageTarget;
}

Iterable<Json> _items(Json j) => (j['items'] as List).cast<Json>();
typedef Area = ({
  String key,
  bool current,
  Count? lessons,
  Performance? practice,
  Performance? mock,
});

class Breakdown extends Report {
  Breakdown(super.j, bool weak)
    : areas = [
        for (final row in _items(j))
          (
            key: row['key'] as String,
            current: row['current'] as bool,
            lessons: weak ? null : parseCount(row['lessons'] as Json),
            practice: !weak
                ? performance(row['practice'] as Json)
                : row['source'] == 'practice'
                ? performance(row)
                : null,
            mock: !weak
                ? performance(row['mock'] as Json)
                : row['source'] == 'mock'
                ? performance(row)
                : null,
          ),
      ];
  final List<Area> areas;
}

typedef Bucket = ({String date, int events, int lessons, Scores results});

class Calendar extends Report {
  Calendar(super.j)
    : buckets = [
        for (final row in _items(j))
          (
            date: row['start'] as String,
            events: row['activity'] as int,
            lessons: row['lesson_events'] as int,
            results: scores(row),
          ),
      ];
  final List<Bucket> buckets;
}

typedef Recall = ({String prompt, List<String> labels});

class Missed extends Report {
  Missed(super.j)
    : questions = [
        for (final row in _items(j))
          (
            prompt: row['prompt'] as String,
            labels: [
              for (final option in (row['options'] as List).cast<Json>())
                option['label'] as String,
            ],
          ),
      ];
  final List<Recall> questions;
}

abstract interface class ProgressRepository {
  Future<Report> load(Query query);
}

class ApiProgress implements ProgressRepository {
  ApiProgress(this.session);
  final Session session;
  @override
  Future<Report> load(Query query) async {
    final owner = session.activeGeneration;
    if (owner == null) throw Failure.unauthorized;
    final view = query.view;
    Future<Json> read(String path, {Window? dates}) async {
      final window = dates ?? query.dates;
      return await session.get(
        'me/$path',
        query: {
          'timezone': 'UTC',
          'start': ?window?.start,
          'end': ?window?.end,
          if (view != ViewKind.overview) ...{
            'offset': query.offset,
            'limit': view == ViewKind.missed ? 1 : reportPageSize,
          },
          if (view == ViewKind.missed) 'locale': query.locale,
        },
      ) as Json;
    }

    if (view == ViewKind.overview) {
      final j = await read('progress');
      // Pin follow-up reads to the same inclusive dates across UTC midnight.
      final window = (start: j['start'] as String, end: j['end'] as String);
      if (owner != session.activeGeneration) throw Failure.unauthorized;
      final parts = await Future.wait([
        read('progress/streaks', dates: window),
        read('progress/readiness', dates: window),
      ]);
      return Overview(j, parts.first, parts.last);
    }
    if (view == ViewKind.missed) return Missed(await read('missed'));
    final j = await read(
      'progress/${view == ViewKind.weak ? 'weak-areas' : view.name}',
    );
    return view == ViewKind.trends || view == ViewKind.activity
        ? Calendar(j)
        : Breakdown(j, view == ViewKind.weak);
  }
}

final progressRepositoryProvider = Provider<ProgressRepository>(
  (ref) => ApiProgress(ref.watch(sessionProvider)),
);
final reportProvider = FutureProvider.autoDispose.family<Report, Query>((
  ref,
  query,
) {
  ref.watch(progressRevisionProvider);
  if (ref.watch(generationProvider) == null) throw Failure.unauthorized;
  return ref.watch(progressRepositoryProvider).load(query);
}, retry: (_, _) => null);
