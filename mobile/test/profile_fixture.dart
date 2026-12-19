import 'dart:convert';

import 'package:dio/dio.dart';

class ProfileFixture {
  String locale = 'fr';
  String? region;
  int version = 2;
  bool conflict = false,
      withdrawn = false,
      expired = false,
      empty = false,
      invalidSource = false,
      jwt = false;
  static const current = '10000000-0000-4000-8000-000000000001';
  static const other = '20000000-0000-4000-8000-000000000002';
  final sessions = [current, other];
  String get token =>
      'test.${base64Url.encode(utf8.encode(jsonEncode({'sid': current})))}.test';
  Map get account => {
    'id': '30000000-0000-4000-8000-000000000003',
    'version': version,
    'locale': locale,
    'region': region,
    'status': 'active',
  };
  ResponseBody? respond(RequestOptions r, bool revoked) {
    final path = r.uri.path;
    ResponseBody reply(int status, [Object? value]) => ResponseBody.fromString(
      value == null ? '' : jsonEncode(value),
      status,
      headers: {
        Headers.contentTypeHeader: ['application/json'],
      },
    );
    if (path.contains('/auth/sessions')) {
      if (revoked) return reply(401);
      if (r.method == 'DELETE') {
        sessions.remove(r.uri.pathSegments.last);
        return reply(204);
      }
      return reply(200, [
        for (final id in sessions)
          {'id': id, 'created': '2026-11-01T12:00:00Z'},
      ]);
    }
    if (path.endsWith('/me') && r.method != 'GET') {
      if (revoked) return reply(401);
      if (r.method == 'DELETE') {
        return reply(r.data['password'] == 'fresh proof' ? 202 : 401);
      }
      if (conflict || r.headers['If-Match'] != '"$version"') return reply(412);
      locale = r.data['locale'];
      region = r.data['region'];
      version++;
      return reply(200, account);
    }
    final fr = r.queryParameters['locale'] == 'fr';
    final guide = {
      'key': 'example',
      'title': fr ? 'Guide fictif' : 'Test guide',
      'revision': 3,
      'review_due': expired ? '2001-01-01' : '2099-01-01',
      'disclaimer': 'Test disclaimer',
      'steps': [
        {
          'instruction': fr ? 'Lire la source' : 'Read sample',
          'checklist': [fr ? 'Exemple de document' : 'Sample document'],
          'handoff': 'https://www.canada.ca/en.html',
        },
      ],
      'sources': [
        {'key': 'guide-ref', 'revision': 2},
      ],
    };
    if (path.endsWith('/guidance')) {
      return reply(200, empty || withdrawn ? [] : [guide]);
    }
    if (path.endsWith('/guidance/example')) {
      return withdrawn ? reply(404) : reply(200, guide);
    }
    if (path.endsWith('/references/guide-ref')) {
      return reply(200, {
        'key': 'guide-ref',
        'revision': 2,
        'review_due': '2099-01-01',
        'effective_until': invalidSource ? '2000-01-01' : null,
        'title': 'Test reference',
        'authority': 'Example',
        'locator': 'Sample',
        'url': 'https://ircc.canada.ca/',
      });
    }
    return null;
  }
}
