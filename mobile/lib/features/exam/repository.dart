import '../../core/network/client.dart';
import '../auth/session.dart';
import '../learning/repository.dart' show Citation, Json;

typedef ExamRules = ({
  int revision,
  int count,
  int seconds,
  int threshold,
  List<String> languages,
  List<String> formats,
});

enum ExamStatus { running, completed, invalidated }

typedef ExamEntry = ({
  String id,
  String locale,
  DateTime started,
  ExamStatus status,
  num? percent,
  bool? passed,
});
typedef ExamHome = ({ExamRules? rules, List<ExamEntry> entries, int? next});
typedef ExamChoice = ({String id, String label});
typedef ExamQuestion = ({
  String id,
  int position,
  String prompt,
  String format,
  List<ExamChoice> options,
  String? saved,
});
typedef ExamReview = ({
  ExamQuestion question,
  bool correct,
  String answer,
  String explanation,
  List<Citation> sources,
});
typedef ExamResult = ({
  int score,
  int total,
  int unanswered,
  int incorrect,
  num percent,
  bool passed,
  int seconds,
  bool timedOut,
});
typedef Attempt = ({
  String id,
  ExamStatus status,
  String locale,
  int version,
  DateTime deadline,
  DateTime serverTime,
  DateTime started,
  bool due,
  bool unavailable,
  List<ExamQuestion> questions,
  ExamResult? result,
  List<ExamReview> review,
});

abstract interface class ExamRepository {
  Future<ExamHome> home(int offset);
  Future<Attempt> create(String locale, String key);
  Future<Attempt> load(String id);
  Future<int> save(Attempt attempt, ExamQuestion q, String choice);
  Future<Attempt> submit(Attempt attempt, {required bool timeout});
}

ExamStatus _status(Json j) => switch (j['state']) {
  'IN_PROGRESS' => ExamStatus.running,
  'COMPLETED' => ExamStatus.completed,
  'INVALIDATED' => ExamStatus.invalidated,
  _ => throw Failure.unexpected,
};

ExamQuestion _question(Json q) => (
  id: q['id'] as String,
  position: q['position'] as int,
  prompt: q['prompt'] as String,
  format: q['format'] as String,
  saved: q['choice'] as String?,
  options: [
    for (final o in (q['options'] as List).cast<Json>())
      (id: o['id'] as String, label: o['label'] as String),
  ],
);

Attempt parseAttempt(Object? data) {
  final j = data as Json;
  final status = _status(j);
  final completed = status == ExamStatus.completed;
  final running = status == ExamStatus.running;
  final unavailable = j['content_unavailable'] == true;
  final due = j['awaiting_finalization'] == true;
  final questions = running && !due && !unavailable
      ? (j['questions'] as List).cast<Json>().map(_question).toList()
      : <ExamQuestion>[];
  if (running && !due && !unavailable && questions.isEmpty) {
    throw Failure.unexpected;
  }
  final r = completed ? j['result'] as Json : null;
  // Only a terminal, authorized response may expose grading details.
  final review = <ExamReview>[];
  if (completed && !unavailable) {
    for (final row in ((j['review'] as List?) ?? []).cast<Json>()) {
      review.add((
        question: _question(row),
        correct: row['correct'] as bool,
        answer: row['correct_answer']['label'] as String,
        explanation: row['explanation'] as String,
        sources: [
          for (final source in (row['sources'] as List).cast<Json>())
            (
              title: source['title'] as String,
              authority: source['authority'] as String,
              locator: source['locator'] as String,
              url: source['url'] as String,
            ),
        ],
      ));
    }
  }
  return (
    id: j['id'] as String,
    status: status,
    locale: j['locale'] as String,
    version: j['version'] as int,
    deadline: DateTime.parse(j['deadline']),
    started: DateTime.parse(j['started']),
    serverTime: DateTime.parse(j['server_time']),
    due: due,
    unavailable: unavailable,
    questions: questions,
    review: review,
    result: r == null
        ? null
        : (
            score: r['score'] as int,
            total: r['total'] as int,
            unanswered: r['unanswered'] as int,
            incorrect: r['incorrect'] as int,
            percent: r['percentage'] as num,
            passed: r['passed'] as bool,
            seconds: r['seconds_taken'] as int,
            timedOut: j['reason'] == 'timeout',
          ),
  );
}

class ApiExams implements ExamRepository {
  ApiExams(this.session);
  final Session session;

  @override
  Future<ExamHome> home(int offset) async {
    final j = await session.get('attempts', query: {'offset': offset}) as Json;
    final rules = j['specification'] as Json?;
    return (
      rules: rules == null
          ? null
          : (
              revision: rules['revision'] as int,
              count: rules['count'] as int,
              seconds: rules['duration_seconds'] as int,
              threshold: rules['threshold'] as int,
              languages: (rules['languages'] as List).cast<String>(),
              formats: (rules['formats'] as List).cast<String>(),
            ),
      entries: [
        for (final row in (j['items'] as List).cast<Json>())
          (
            id: row['id'] as String,
            status: _status(row),
            locale: row['locale'] as String,
            started: DateTime.parse(row['started']).toLocal(),
            percent: row['percentage'] as num?,
            passed: row['passed'] as bool?,
          ),
      ],
      next: j['next_offset'] as int?,
    );
  }

  @override
  Future<Attempt> create(String locale, String key) async => parseAttempt(
    await session.examWrite(creationKey: key, body: {'locale': locale}),
  );
  @override
  Future<Attempt> load(String id) async =>
      parseAttempt(await session.get('attempts/$id'));
  @override
  Future<int> save(Attempt attempt, ExamQuestion q, String choice) async {
    final j = await session.examWrite(
      id: attempt.id,
      position: q.position,
      version: attempt.version,
      body: {'revision': q.id, 'choice': choice},
    ) as Json;
    return j['version'] as int;
  }

  @override
  Future<Attempt> submit(Attempt attempt, {required bool timeout}) async =>
      parseAttempt(
        await session.examWrite(
          id: attempt.id,
          version: timeout ? null : attempt.version,
          timeoutOnly: timeout,
        ),
      );
}
