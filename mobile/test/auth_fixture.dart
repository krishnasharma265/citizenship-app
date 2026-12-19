import 'dart:convert';

import 'profile_fixture.dart';
import 'progress_fixture.dart';
import 'exam_fixture.dart';
import 'practice_fixture.dart';
import 'learning_fixture.dart';

import 'dart:async';
import 'dart:typed_data';

import 'package:citizenpath/core/config/app_config.dart';
import 'package:citizenpath/core/network/client.dart';
import 'package:citizenpath/core/storage/token_store.dart';
import 'package:dio/dio.dart';

class MemoryStore implements TokenStore {
  MemoryStore([this.secret]);
  String? secret;
  bool writeError = false, clearError = false;
  @override
  Future<String?> read() async => secret;
  @override
  Future<void> save(String value) async {
    if (writeError) throw StateError('locked');
    secret = value;
  }

  @override
  Future<void> clear() async {
    if (clearError) throw StateError('locked');
    secret = null;
  }
}

class IdentityServer implements HttpClientAdapter {
  final profile = ProfileFixture();
  final progress = ProgressFixture();
  final learning = LearningFixture();
  final practice = PracticeFixture();
  final exams = ExamFixture();
  int rotations = 0, reads = 0;
  bool offline = false, revoked = false, malformed = false, denyFirst = false;
  Completer<void>? hold;
  final rotationStarted = Completer<void>();
  final calls = <RequestOptions>[];
  ApiClient client() => ApiClient(
    AppConfig.parse(
      environment: 'production',
      backend: 'https://app.example.org',
    ),
    adapter: this,
  );
  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? data,
    Future<void>? cancelFuture,
  ) async {
    calls.add(options);
    if (offline) {
      throw DioException(
        requestOptions: options,
        type: DioExceptionType.connectionError,
      );
    }
    ResponseBody result(int status, [String body = '', String? cookie]) =>
        ResponseBody.fromString(
          body,
          status,
          headers: {
            Headers.contentTypeHeader: ['application/json'],
            if (cookie != null)
              'set-cookie': [
                '__Host-cp_$cookie; Path=/; HttpOnly; SameSite=Strict; Secure',
              ],
          },
        );
    final path = options.uri.pathSegments.last;
    final profileReply = profile.respond(options, revoked);
    if (profileReply != null) return profileReply;
    final progressReply = progress.respond(options, revoked);
    if (progressReply != null) return progressReply;
    final examReply = exams.respond(options, revoked: revoked);
    if (examReply != null) return examReply;
    final practiceReply = practice.respond(options, revoked: revoked);
    if (practiceReply != null) return practiceReply;
    final learningReply = learning.respond(options, revoked: revoked);
    if (learningReply != null) return learningReply;
    if (path == 'context') {
      final csrf = 'c' * 48;
      return result(200, '{"csrf_token":"$csrf"}', 'csrf=$csrf');
    }
    if (path == 'me') {
      reads++;
      if (revoked ||
          denyFirst && options.headers['Authorization'] == 'Bearer access1') {
        return result(401);
      }
      return result(200, jsonEncode(profile.account));
    }
    if (options.method == 'DELETE') return result(204);
    if (path == 'refresh' || path == 'session') {
      rotations++;
      if (hold != null) rotationStarted.complete();
      await hold?.future;
      if (revoked) return result(401);
      final secret = '$rotations' * 64;
      return result(
        200,
        '{"access_token":"${profile.jwt ? profile.token : 'access$rotations'}","expires_in":600,"token_type":"bearer"}',
        malformed ? null : 'refresh=$secret',
      );
    }
    return result(['verify', 'reset'].contains(path) ? 204 : 202);
  }

  @override
  void close({bool force = false}) {}
}
