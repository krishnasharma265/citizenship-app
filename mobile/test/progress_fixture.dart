import 'dart:convert';

import 'package:dio/dio.dart';

class ProgressFixture {
  bool empty = false, ready = false;
  ResponseBody? respond(RequestOptions request, bool revoked) {
    final q = request.queryParameters;
    if (q['timezone'] != 'UTC') return null;
    if (revoked) return ResponseBody.fromString('', 401);
    final metric = request.uri.pathSegments.last;
    final offset = q['offset'] ?? 0;
    final score = {
      'count': empty ? 0 : 8,
      'correct': 0,
      'accuracy': empty ? null : 0,
      'classification': empty
          ? 'insufficient_evidence'
          : 'low_observed_accuracy',
    };
    final mock = {
      'count': empty ? 0 : 10,
      'correct': empty ? 0 : 7,
      'accuracy': empty ? null : 70,
      'classification': empty ? 'insufficient_evidence' : 'mixed',
    };
    final scores = {'practice': score, 'mock': mock};
    final lessons = {
      'completed': empty ? 0 : 1,
      'total': empty ? 0 : 2,
      'percent': empty ? null : 50,
    };
    final area = {
      'key': switch (metric) {
        'topics' => 'two',
        'chapters' => 'one',
        _ => 'sample',
      },
      'current': true,
    };
    final data = <String, dynamic>{
      'start': q['start'] ?? '2026-09-21',
      'end': q['end'] ?? '2026-12-19',
      ...switch (metric) {
        'progress' => {
          ...scores,
          'lessons': lessons,
          'lesson_events': empty ? 0 : 1,
          'examinations': {
            'completed': empty ? 0 : 1,
            'passed': 0,
            'pass_rate': empty ? null : 0,
            'average_percentage': empty ? null : 70,
          },
        },
        'streaks' => {
          'current': empty ? 0 : 3,
          'longest': empty ? 0 : 9,
          'active_days': empty ? 0 : 14,
        },
        'readiness' => {
          'status': ready ? 'meets_study_targets' : 'insufficient_evidence',
          'reasons': ready
              ? ['all_study_targets_met']
              : ['need_20_practice_answers', 'need_3_completed_mocks'],
          'practice_count': empty ? 0 : 8,
          'practice_accuracy': empty ? null : 0,
          'practice_target': 80,
          'recent_mocks': empty ? 0 : 1,
          'recent_passes': 0,
          'required_recent_passes': 2,
          'topics_covered': empty ? 0 : 1,
          'topics_total': 2,
          'coverage': empty ? 0 : 50,
          'coverage_target': 60,
        },
        _ => {
          'items': empty
              ? []
              : [
                  switch (metric) {
                    'missed' => {
                      'prompt': 'Recall $offset',
                      'options': [
                        {'label': 'First'},
                        {'label': 'Second'},
                      ],
                      'answer': 'hidden',
                    },
                    'activity' || 'trends' => {
                      ...scores,
                      'start': '2026-12-14',
                      'activity': 19,
                      'lesson_events': 1,
                    },
                    'weak-areas' => {...area, ...score, 'source': 'practice'},
                    _ => {...area, ...scores, 'lessons': lessons},
                  },
                ],
          'next_offset': metric == 'missed' && offset == 0 ? 1 : null,
        },
      },
    };
    return ResponseBody.fromString(
      jsonEncode(data),
      200,
      headers: {
        Headers.contentTypeHeader: ['application/json'],
      },
    );
  }
}
