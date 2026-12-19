import 'dart:convert';

import 'package:dio/dio.dart';

class PracticeFixture {
  static const id = '11111111-1111-4111-8111-111111111111';
  static const first = '22222222-2222-4222-8222-222222222222';
  static const second = '33333333-3333-4333-8333-333333333333';
  bool rejectStart = false;
  bool empty = false,
      lost = false,
      withdrawn = false,
      expired = false,
      conflict = false;
  int answered = 0, length = 2;
  String locale = 'en';
  final stored = <String, Map<String, Object>>{};
  ResponseBody? respond(RequestOptions request, {required bool revoked}) {
    final path = request.uri.path;
    if (!path.contains('/practice/') && !path.endsWith('/me/practice')) {
      return null;
    }
    ResponseBody reply(Object? data, [int status = 200]) =>
        ResponseBody.fromString(
          jsonEncode(data),
          status,
          headers: {
            Headers.contentTypeHeader: ['application/json'],
          },
        );
    final guest = !request.headers.containsKey('Authorization');
    if (!guest && revoked) return reply(null, 401);
    if (path.endsWith('/sessions')) {
      if (rejectStart) return reply({}, 401);
      if (empty) return reply({'code': 'insufficient_questions'}, 409);
      locale = request.data['locale'];
      length = request.data['length'];
      answered = 0;
    }
    if (path.endsWith('/me/practice')) {
      return reply([
        {
          'id': id,
          'locale': locale,
          'length': length,
          'started': '2026-11-01T09:00:00Z',
          'completed_at': answered == length ? '2026-11-01T09:05:00Z' : null,
          'results': [
            if (answered > 0) {'revision': first, 'correct': true},
            if (answered > 1) {'revision': second, 'correct': false},
          ],
        },
      ]);
    }
    if (expired) return reply({}, 404);
    if (withdrawn) return reply({}, 410);
    final fr = locale == 'fr';
    if (path.endsWith('/answers')) {
      if (conflict) return reply({}, 409);
      final key = request.headers['Idempotency-Key'] as String;
      final grade = stored.putIfAbsent(key, () {
        answered++;
        return {
          'correct': answered == 1,
          'correct_answer': {
            'id': 'a',
            'label': answered == 1
                ? 'A'
                : fr
                ? 'Vrai'
                : 'True',
          },
          'explanation': fr ? 'Explication de test' : 'Test explanation',
          'completed': answered == length,
          'sources': [
            {
              'title': fr ? 'Référence de test' : 'Test reference',
              'authority': 'Fixture',
              'locator': '1',
              'url': 'https://www.canada.ca/',
            },
          ],
        };
      });
      if (lost) {
        lost = false;
        throw DioException(
          requestOptions: request,
          type: DioExceptionType.receiveTimeout,
        );
      }
      return reply(grade);
    }
    return reply({
      'id': id,
      'locale': locale,
      'length': length,
      'completed': answered == length,
      if (guest && request.method == 'POST') 'guest_token': 'g' * 43,
      if (answered < length) ...{
        'position': answered + 1,
        'question': {
          'id': answered == 0 ? first : second,
          'format': answered == 0 ? 'multiple_choice' : 'true_false',
          'prompt': answered == 0
              ? (fr ? 'Choisissez une lettre' : 'Pick a letter')
              : (fr ? 'Une affirmation' : 'A statement'),
          'options': [
            {
              'id': 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
              'label': answered == 0
                  ? 'A'
                  : fr
                  ? 'Vrai'
                  : 'True',
            },
            {
              'id': 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
              'label': answered == 0
                  ? 'B'
                  : fr
                  ? 'Faux'
                  : 'False',
            },
          ],
        },
      },
    }, request.method == 'POST' ? 201 : 200);
  }
}
