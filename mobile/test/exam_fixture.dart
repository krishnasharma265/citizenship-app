import 'dart:convert';

import 'package:dio/dio.dart';

// Deliberately different from the deployed specification.
class ExamFixture {
  static const id = '12345678-1234-4123-8123-123456789abc';
  final start = DateTime.utc(2031, 2, 4);
  int elapsed = 7, version = 1;
  bool exists = false,
      shortage = false,
      withdrawn = false,
      invalid = false,
      complete = false,
      hidden = false;
  bool loseCreation = false, loseSave = false, loseSubmit = false;
  String language = 'en';
  final answers = <int, String>{};
  String get status => invalid
      ? 'INVALIDATED'
      : complete
      ? 'COMPLETED'
      : 'IN_PROGRESS';
  bool get due => elapsed >= 90;
  Map<String, Object?> view() {
    final fr = language == 'fr';
    final prompts = [
      for (int i = 1; i <= 2; i++)
        {
          'position': i,
          'id': 'item-$i',
          'choice': answers[i],
          'format': i == 1 ? 'multiple_choice' : 'true_false',
          'prompt': i == 1
              ? (fr ? 'Choix de test' : 'Sample question')
              : (fr ? 'Énoncé de test' : 'Sample statement'),
          'options': [
            {
              'id': 'a',
              'label': i == 1
                  ? 'Alpha'
                  : fr
                  ? 'Vrai'
                  : 'True',
            },
            {
              'id': 'b',
              'label': i == 1
                  ? 'Beta'
                  : fr
                  ? 'Faux'
                  : 'False',
            },
          ],
        },
    ];
    return {
      'id': id,
      'state': status,
      'locale': language,
      'version': version,
      'started': start.toIso8601String(),
      'deadline': start.add(const Duration(seconds: 90)).toIso8601String(),
      'server_time': start.add(Duration(seconds: elapsed)).toIso8601String(),
      if (!invalid && !complete) ...{
        if (due)
          'awaiting_finalization': true
        else if (withdrawn)
          'content_unavailable': true
        else
          'questions': prompts,
      },
      if (complete) ...{
        'reason': due ? 'timeout' : 'manual',
        'result': {
          'score': 1,
          'total': 2,
          'unanswered': 1,
          'incorrect': 1,
          'percentage': 50,
          'passed': true,
          'seconds_taken': 65,
        },
        if (!hidden)
          'review': [
            for (final q in prompts)
              {
                ...q,
                'correct': q['position'] == 1,
                'correct_answer': {'label': 'Beta'},
                'explanation': 'Authorized explanation',
                'sources': [
                  {
                    'title': 'Test citation',
                    'authority': 'Fixture',
                    'locator': 'A',
                    'url': 'https://www.canada.ca/',
                  },
                ],
              },
          ],
      },
    };
  }

  ResponseBody? respond(RequestOptions request, {required bool revoked}) {
    final path = request.uri.path;
    if (!path.startsWith('/api/v1/attempts')) return null;
    ResponseBody reply(Object body, [int status = 200]) =>
        ResponseBody.fromString(
          jsonEncode(body),
          status,
          headers: {
            Headers.contentTypeHeader: ['application/json'],
          },
        );
    Never lost() => throw DioException(
      requestOptions: request,
      type: DioExceptionType.receiveTimeout,
    );
    if (revoked || !request.headers.containsKey('Authorization')) {
      return reply({}, 401);
    }
    if (path.endsWith('/attempts')) {
      if (request.method == 'GET') {
        return reply({
          'specification': {
            'count': 2,
            'duration_seconds': 90,
            'threshold': 1,
            'revision': 8,
            'languages': ['en', 'fr'],
            'formats': ['multiple_choice', 'true_false'],
          },
          'items': [
            if (exists)
              {
                'id': id,
                'state': status,
                'started': start.toIso8601String(),
                'locale': language,
                'passed': complete ? true : null,
                'percentage': complete ? 50 : null,
              },
          ],
          'next_offset': null,
        });
      }
      if (shortage) return reply({}, 503);
      final replay = exists;
      exists = true;
      language = request.data['locale'];
      if (loseCreation) {
        loseCreation = false;
        lost();
      }
      return reply(view(), replay ? 200 : 201);
    }
    if (!exists) return reply({}, 404);
    if (request.method == 'GET') return reply(view());
    if (path.endsWith('/submit')) {
      if (request.queryParameters['timeout_only'] == true && !due) {
        return reply(view());
      }
      if (!due && request.headers['If-Match'] != '"$version"') {
        return reply({}, 412);
      }
      invalid = withdrawn;
      complete = !invalid;
      if (loseSubmit) {
        loseSubmit = false;
        lost();
      }
      return reply(view());
    }
    if (due || complete) return reply({}, 409);
    if (request.headers['If-Match'] != '"$version"') return reply({}, 412);
    answers[int.parse(request.uri.pathSegments.last)] = request.data['choice'];
    version++;
    if (loseSave) {
      loseSave = false;
      lost();
    }
    return reply({'version': version});
  }
}
