import 'dart:convert';

import 'package:dio/dio.dart';

/// Synthetic wire data only. No educational material is bundled in the app.
class LearningFixture {
  bool rejectFirstAccess = false;
  bool empty = true,
      withdrawn = false,
      expired = false,
      completed = false,
      removedOnSave = false;
  ResponseBody? respond(RequestOptions request, {required bool revoked}) {
    final path = request.uri.path;
    final fr = request.queryParameters['locale'] == 'fr';
    ResponseBody reply(Object? body, [int code = 200]) =>
        ResponseBody.fromString(
          body == null ? '' : jsonEncode(body),
          code,
          headers: {
            Headers.contentTypeHeader: ['application/json'],
          },
        );
    if (path.contains('/me/') && revoked) return reply(null, 401);
    final count = {
      'completed': completed ? 1 : 0,
      'total': empty ? 0 : 2,
      'percent': empty
          ? null
          : completed
          ? 50
          : 0,
    };
    if (path.contains('/me/completions/')) {
      if (rejectFirstAccess &&
          request.headers['Authorization'] == 'Bearer access1') {
        return reply(null, 401);
      }
      if (removedOnSave) return reply(null, 404);
      completed = true;
      return reply(null, 204);
    }
    if (path.contains('/me/progress')) {
      final metric = request.uri.pathSegments.last;
      if (metric == 'progress') return reply({'lessons': count});
      if (metric == 'streaks') return reply({'current': empty ? 0 : 4});
      return reply({
        'items': empty
            ? []
            : [
                switch (metric) {
                  'activity' => {
                    'start': '2026-12-18',
                    'activity': 3,
                    'lesson_events': completed ? 1 : 0,
                  },
                  'weak-areas' => {
                    'current': true,
                    'key': 'sample',
                    'classification': 'low_observed_accuracy',
                    'source': 'practice',
                    'accuracy': 40,
                  },
                  _ => {
                    'current': true,
                    'key': metric == 'chapters' ? 'one' : 'two',
                    'lessons': count,
                  },
                },
              ],
        'next_offset': null,
      });
    }
    Map<String, Object> item(String key, String title) => {
      'key': key,
      'title': title,
      'revision': 1,
      'review_due': '2099-01-01',
    };
    if (path.contains('/learning/')) {
      if (empty) return reply([]);
      return reply([
        switch (request.uri.pathSegments.last) {
          'chapter' => item('one', fr ? 'Chapitre exemple' : 'Example chapter'),
          'topic' => item('two', fr ? 'Thème exemple' : 'Example topic'),
          _ => item('sample', fr ? 'Notion exemple' : 'Example concept'),
        },
      ]);
    }
    final first = item('first', fr ? 'Première leçon' : 'First lesson'),
        second = item('second', fr ? 'Autre leçon' : 'Another lesson');
    if (path.endsWith('/lessons')) return reply(empty ? [] : [first, second]);
    if (path.contains('/lessons/')) {
      if (withdrawn) return reply(null, 404);
      return reply({
        ...path.endsWith('/first') ? first : second,
        'topic': {'key': 'two'},
        'revision_id': '00000000-0000-4000-8000-000000000001',
        'body': fr ? 'Texte exemple' : 'Sample paragraph',
        'sources': [
          {'key': 'ref', 'revision': 1},
        ],
      });
    }
    if (path.endsWith('/references/ref')) {
      return reply({
        ...item('ref', fr ? 'Référence fictive' : 'Reference'),
        'effective_until': expired ? '2001-01-01' : null,
        'authority': fr ? 'Exemple' : 'Authority',
        'locator': 'Section 1',
        'url': 'https://www.canada.ca/',
      });
    }
    return null;
  }
}
