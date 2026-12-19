import 'package:dio/dio.dart';

import '../config/app_config.dart';

enum Failure implements Exception {
  storage,
  cancelled,
  offline,
  timeout,
  unauthorized,
  forbidden,
  missing,
  conflict,
  withdrawn,
  invalid,
  throttled,
  unavailable,
  transport,
  unexpected;

  static Failure from(DioException error) => switch (error.type) {
    DioExceptionType.cancel => cancelled,
    DioExceptionType.connectionTimeout ||
    DioExceptionType.sendTimeout ||
    DioExceptionType.receiveTimeout => timeout,
    DioExceptionType.connectionError => offline,
    DioExceptionType.badCertificate => transport,
    DioExceptionType.badResponse => switch (error.response?.statusCode) {
      401 => unauthorized,
      403 => forbidden,
      404 => missing,
      409 || 410 || 412 => conflict,
      400 || 422 || 428 => invalid,
      429 => throttled,
      final int s when s >= 500 => unavailable,
      _ => unexpected,
    },
    _ => unexpected,
  };
}

/// Owns its transport. Platform callers supply a relative v1 resource, never a URL.
final class ApiClient {
  ApiClient(AppConfig config, {HttpClientAdapter? adapter})
    : _dio = Dio(
        BaseOptions(
          baseUrl: config.origin.origin,
          connectTimeout: config.timeout,
          sendTimeout: config.timeout,
          receiveTimeout: config.timeout,
          followRedirects: false,
          receiveDataWhenStatusError: false,
          headers: {'Accept': 'application/json'},
        ),
      ) {
    if (adapter != null) _dio.httpClientAdapter = adapter;
  }

  final Dio _dio;

  Future<Object?> request(
    String resource, {
    String method = 'GET',
    Map<String, dynamic>? query,
    Object? body,
    CancelToken? cancellation,
  }) {
    if (!RegExp(r'^[a-zA-Z0-9_-]+(/[a-zA-Z0-9_-]+)*$').hasMatch(resource)) {
      throw Failure.invalid;
    }
    return _send('/api/v1/$resource', method, query, body, cancellation);
  }

  Future<bool> live(CancelToken cancellation) async {
    final data = await _send('/health/live', 'GET', null, null, cancellation);
    return data is Map && data['status'] == 'ok';
  }

  Future<Object?> _send(
    String path,
    String method,
    Map<String, dynamic>? query,
    Object? body,
    CancelToken? cancellation,
  ) async {
    try {
      final result = await _dio.request<Object?>(
        path,
        data: body,
        queryParameters: query,
        options: Options(method: method),
        cancelToken: cancellation,
      );
      return result.data;
    } on DioException catch (e) {
      throw Failure.from(e);
    }
  }

  String get origin => _dio.options.baseUrl;
  String get _prefix => origin.startsWith('https://') ? '__Host-' : '';

  String _cookie(Response<Object?> response, String name) {
    final entries = response.headers['set-cookie'] ?? const <String>[];
    final matches = entries.where((line) => line.startsWith('$name='));
    if (matches.length != 1) throw Failure.unexpected;
    final parts = matches.single.split(';');
    final flags = parts.skip(1).map((s) => s.trim().toLowerCase()).toSet();
    final value = parts.first.substring(name.length + 1);
    if (!flags.containsAll({'httponly', 'samesite=strict', 'path=/'}) ||
        (_prefix.isNotEmpty && !flags.contains('secure')) ||
        !RegExp(r'^[a-zA-Z0-9._-]{32,256}$').hasMatch(value)) {
      throw Failure.unexpected;
    }
    return value;
  }

  // Each write owns its context. No shared cookie jar or global authorization.
  Future<Response<Object?>> _write(
    String operation, {
    Object? body,
    String? refresh,
    String? bearer,
    String method = 'POST',
    String? guest,
    String? submission,
    int? version,
    bool timeoutOnly = false,
  }) async {
    try {
      final context = await _dio.get<Object?>('/api/v1/auth/context');
      final name = '${_prefix}cp_csrf';
      final csrf = _cookie(context, name);
      if (context.data case {'csrf_token': String token} when token == csrf) {
        if (refresh != null &&
            !RegExp(r'^[a-zA-Z0-9_-]{64}$').hasMatch(refresh)) {
          throw Failure.unauthorized;
        }
        return await _dio.request<Object?>(
          '/api/v1/$operation',
          queryParameters: timeoutOnly ? {'timeout_only': true} : null,
          data: body,
          options: Options(
            method: method,
            headers: {
              'Origin': origin,
              'X-CSRF-Token': csrf,
              'Cookie': [
                '$name=$csrf',
                if (refresh != null) '${_prefix}cp_refresh=$refresh',
              ].join('; '),
              if (bearer != null) 'Authorization': 'Bearer $bearer',
              'X-Practice-Token': ?guest,
              'Idempotency-Key': ?submission,
              if (version != null) 'If-Match': '"$version"',
            },
          ),
        );
      }
      throw Failure.unexpected;
    } on DioException catch (e) {
      if (e.response?.statusCode == 410 && operation.startsWith('practice/')) {
        throw Failure.withdrawn;
      }
      throw Failure.from(e);
    }
  }

  Future<Object?> examWrite(
    String bearer, {
    String? id,
    int? position,
    int? version,
    Map<String, Object>? body,
    String? creationKey,
    bool timeoutOnly = false,
  }) async {
    if (id != null && !RegExp(r'^[a-f0-9-]{36}$').hasMatch(id)) {
      throw Failure.invalid;
    }
    final path = id == null
        ? 'attempts'
        : position == null
        ? 'attempts/$id/submit'
        : 'attempts/$id/answers/$position';
    final response = await _write(
      path,
      bearer: bearer,
      body: body,
      method: position == null ? 'POST' : 'PUT',
      version: version,
      submission: creationKey,
      timeoutOnly: timeoutOnly,
    );
    return response.data;
  }

  Future<Object?> practicePost(
    Map<String, Object> body, {
    String? bearer,
    String? guest,
    String? submission,
  }) async {
    if (guest != null && (bearer != null || submission == null)) {
      throw Failure.invalid;
    }
    if (submission != null && guest == null && bearer == null) {
      throw Failure.unauthorized;
    }
    final response = await _write(
      submission == null ? 'practice/sessions' : 'practice/answers',
      body: body,
      bearer: bearer,
      guest: guest,
      submission: submission,
    );
    return response.data;
  }

  Future<Object?> guestPractice(String id, String token) async {
    if (!RegExp(r'^[a-f0-9-]{36}$').hasMatch(id)) throw Failure.invalid;
    try {
      return (await _dio.get<Object?>(
        '/api/v1/practice/sessions/$id',
        options: Options(headers: {'X-Practice-Token': token}),
      )).data;
    } on DioException catch (e) {
      if (e.response?.statusCode == 410) throw Failure.withdrawn;
      throw Failure.from(e);
    }
  }

  Future<void> account(AccountAction action, Map<String, String> body) async {
    await _write('auth/${action.name}', body: body);
  }

  Future<Credentials> exchange({
    Map<String, String>? login,
    String? refresh,
  }) async {
    final response = await _write(
      login == null ? 'auth/refresh' : 'auth/session',
      body: login,
      refresh: refresh,
    );
    final rotated = _cookie(response, '${_prefix}cp_refresh');
    if (response.data
        case {
          'access_token': String access,
          'expires_in': int seconds,
          'token_type': 'bearer',
        }
        when access.isNotEmpty &&
            seconds > 0 &&
            rotated != refresh &&
            RegExp(r'^[a-zA-Z0-9_-]{64}$').hasMatch(rotated)) {
      return Credentials(
        access,
        rotated,
        DateTime.now().add(Duration(seconds: seconds)),
      );
    }
    throw Failure.unexpected;
  }

  Future<Object?> editProfile(
    String bearer,
    int version,
    String locale,
    String? region,
  ) async {
    final response = await _write(
      'me',
      method: 'PATCH',
      bearer: bearer,
      version: version,
      body: {'locale': locale, 'region': region},
    );
    if (response.statusCode != 200) throw Failure.unexpected;
    return response.data;
  }

  Future<void> revokeSession(String bearer, String id) async {
    if (!RegExp(r'^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$').hasMatch(id)) {
      throw Failure.invalid;
    }
    final result = await _write(
      'auth/sessions/$id',
      method: 'DELETE',
      bearer: bearer,
    );
    if (result.statusCode != 204) throw Failure.unexpected;
  }

  Future<void> closeAccount(String bearer, String password, String? otp) async {
    final response = await _write(
      'me',
      method: 'DELETE',
      bearer: bearer,
      body: {'password': password, 'otp': ?otp},
    );
    if (response.statusCode != 202) throw Failure.unexpected;
  }

  Future<void> revoke(String bearer) async {
    await _write('auth/session', method: 'DELETE', bearer: bearer);
  }

  Future<void> complete(String revision, String bearer) async {
    if (!RegExp(r'^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$')
        .hasMatch(revision)) {
      throw Failure.invalid;
    }
    final response = await _write(
      'me/completions/$revision',
      method: 'PUT',
      bearer: bearer,
    );
    if (response.statusCode != 204) throw Failure.unexpected;
  }

  Future<Object?> authenticatedGet(
    String resource,
    String bearer, {
    Map<String, dynamic>? query,
  }) async {
    if (!RegExp(r'^[a-zA-Z0-9_-]+(/[a-zA-Z0-9_-]+)*$').hasMatch(resource)) {
      throw Failure.invalid;
    }
    try {
      return (await _dio.get<Object?>(
        '/api/v1/$resource',
        queryParameters: query,
        options: Options(headers: {'Authorization': 'Bearer $bearer'}),
      )).data;
    } on DioException catch (e) {
      if (e.response?.statusCode == 410 && resource.startsWith('practice/')) {
        throw Failure.withdrawn;
      }
      throw Failure.from(e);
    }
  }

  void close() => _dio.close(force: true);
}

enum AccountAction { register, verify, resend, recovery, reset }

class Credentials {
  Credentials(this.access, this.refresh, this.expires);
  final String access, refresh;
  final DateTime expires;
}
