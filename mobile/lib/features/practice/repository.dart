import '../../core/network/idempotency.dart';

import '../../core/network/client.dart';
import '../auth/session.dart';
import '../learning/repository.dart' show Citation, Json;

enum Difficulty { introductory, intermediate, advanced }

enum QuestionKind { multipleChoice, trueFalse }

typedef Configuration = ({
  String locale,
  int length,
  String? chapter,
  String? topic,
  String? concept,
  Difficulty? difficulty,
});
typedef Choice = ({String id, String label});
typedef Prompt = ({
  String id,
  String text,
  QuestionKind kind,
  List<Choice> options,
  int position,
});
typedef Turn = ({String session, String locale, int length, Prompt? prompt});
typedef Start = ({Turn turn, String? guest});
typedef Grade = ({
  bool correct,
  String answer,
  String explanation,
  List<Citation> sources,
  bool completed,
});
typedef PastSession = ({
  String id,
  DateTime started,
  String locale,
  int length,
  bool completed,
  Map<String, bool> results,
});

class Submission {
  Submission(this.session, this.revision, this.choice) : key = newRequestKey();
  final String session, revision, choice, key;
  Map<String, Object> get body => {
    'session_id': session,
    'revision': revision,
    'choice': choice,
  };
}

abstract interface class PracticeRepository {
  Future<Start> create(Configuration config);
  Future<Turn> resume(String id, String? guest);
  Future<Grade> submit(Submission answer, String? guest);
  Future<List<PastSession>> history(int offset);
}

class ApiPractice implements PracticeRepository {
  ApiPractice(this.api, this.session, this.member);
  final ApiClient api;
  final Session session;
  final bool member;

  Turn _turn(Json json) {
    final question = json['question'] as Json?;
    if ((question == null) != (json['completed'] == true)) {
      throw Failure.unexpected;
    }
    // Parse only the learner-facing prompt fields. Grading has a separate model.
    return (
      session: json['id'] as String,
      locale: json['locale'] as String,
      length: json['length'] as int,
      prompt: question == null
          ? null
          : (
              id: question['id'] as String,
              text: question['prompt'] as String,
              position: json['position'] as int,
              kind: switch (question['format']) {
                'true_false' => QuestionKind.trueFalse,
                'multiple_choice' => QuestionKind.multipleChoice,
                _ => throw Failure.unexpected,
              },
              options: [
                for (final option in (question['options'] as List).cast<Json>())
                  (
                    id: option['id'] as String,
                    label: option['label'] as String,
                  ),
              ],
            ),
    );
  }

  @override
  Future<Start> create(Configuration config) async {
    final body = <String, Object>{
      'length': config.length,
      'locale': config.locale,
      'chapter': ?config.chapter,
      'topic': ?config.topic,
      'concept': ?config.concept,
      'difficulty': ?config.difficulty?.name,
    };
    final json =
        (member
                ? await session.practicePost(body)
                : await api.practicePost(body))
            as Json;
    final token = json['guest_token'] as String?;
    if (member
        ? token != null
        : token == null || !RegExp(r'^[a-zA-Z0-9_-]{43}$').hasMatch(token)) {
      throw Failure.unexpected;
    }
    return (turn: _turn(json), guest: token);
  }

  @override
  Future<Turn> resume(String id, String? guest) async {
    if (member != (guest == null)) throw Failure.unauthorized;
    final json = guest == null
        ? await session.get('practice/sessions/$id')
        : await api.guestPractice(id, guest);
    final turn = _turn(json as Json);
    if (turn.session != id) throw Failure.unexpected;
    return turn;
  }

  @override
  Future<Grade> submit(Submission answer, String? guest) async {
    if (member != (guest == null)) throw Failure.unauthorized;
    final result =
        (guest == null
                ? await session.practicePost(
                    answer.body,
                    submission: answer.key,
                  )
                : await api.practicePost(
                    answer.body,
                    guest: guest,
                    submission: answer.key,
                  ))
            as Json;
    return (
      correct: result['correct'] as bool,
      answer: result['correct_answer']['label'] as String,
      explanation: result['explanation'] as String,
      completed: result['completed'] as bool,
      sources: [
        for (final source in (result['sources'] as List).cast<Json>())
          (
            title: source['title'] as String,
            authority: source['authority'] as String,
            locator: source['locator'] as String,
            url: source['url'] as String,
          ),
      ],
    );
  }

  @override
  Future<List<PastSession>> history(int offset) async {
    if (!member) throw Failure.unauthorized;
    final rows =
        await session.get('me/practice', query: {'offset': offset}) as List;
    return [
      for (final row in rows.cast<Json>())
        (
          id: row['id'] as String,
          started: DateTime.parse(row['started']).toLocal(),
          locale: row['locale'] as String,
          length: row['length'] as int,
          completed: row['completed_at'] != null,
          results: {
            for (final result in (row['results'] as List).cast<Json>())
              result['revision'] as String: result['correct'] as bool,
          },
        ),
    ];
  }
}
