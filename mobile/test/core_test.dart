import 'dart:async';
import 'dart:typed_data';

import 'package:citizenpath/core/config/app_config.dart';
import 'package:citizenpath/core/network/client.dart';
import 'package:citizenpath/core/storage/token_store.dart';
import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeTransport implements HttpClientAdapter {
  FakeTransport(this.status, {this.error});
  final int status;
  final DioExceptionType? error;
  RequestOptions? last;
  bool closed = false;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? data,
    Future<void>? cancelFuture,
  ) async {
    last = options;
    if (error != null) {
      throw DioException(requestOptions: options, type: error!);
    }
    return ResponseBody.fromString(
      status == 200 ? '{"status":"ok"}' : '{"message":"private"}',
      status,
      headers: {
        Headers.contentTypeHeader: ['application/json'],
      },
    );
  }

  @override
  void close({bool force = false}) {
    closed = true;
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  final config = AppConfig.parse(environment: 'testing', seconds: '5');
  test('configuration fails closed for release and malformed origins', () {
    for (final value in [
      '',
      'http://example.org',
      'https://id:password@example.org',
      'https://example.org/api',
      'https://example.org?secret=x',
      'https://example.org#anchor',
    ]) {
      expect(
        () => AppConfig.parse(environment: 'production', backend: value),
        throwsFormatException,
      );
    }
    expect(
      () => AppConfig.parse(environment: 'development', release: true),
      throwsFormatException,
    );
    expect(
      () => AppConfig.parse(environment: 'unknown'),
      throwsFormatException,
    );
    expect(
      () => AppConfig.parse(environment: 'testing', seconds: '0'),
      throwsFormatException,
    );
    expect(
      () => AppConfig.parse(
        environment: 'development',
        backend: 'http://remote.example',
      ),
      throwsFormatException,
    );
    expect(
      AppConfig.parse(
        environment: 'production',
        backend: 'https://server.example',
        release: true,
      ).environment,
      Environment.production,
    );
  });

  test('versioned client, liveness path, timeouts and close', () async {
    final fake = FakeTransport(200);
    final client = ApiClient(config, adapter: fake);
    expect(await client.live(CancelToken()), isTrue);
    expect(fake.last!.path, '/health/live');
    expect(fake.last!.followRedirects, isFalse);
    expect(fake.last!.connectTimeout, const Duration(seconds: 5));
    await client.request('me/progress', query: {'limit': 10});
    expect(fake.last!.uri.path, '/api/v1/me/progress');
    expect(fake.last!.uri.queryParameters['limit'], '10');
    expect(
      () => client.request('https://elsewhere.example'),
      throwsA(Failure.invalid),
    );
    expect(() => client.request('../admin'), throwsA(Failure.invalid));
    client.close();
    expect(fake.closed, isTrue);
  });

  test('network errors do not forward server content', () async {
    for (final entry in {
      401: Failure.unauthorized,
      403: Failure.forbidden,
      404: Failure.missing,
      409: Failure.conflict,
      422: Failure.invalid,
      429: Failure.throttled,
      503: Failure.unavailable,
    }.entries) {
      final client = ApiClient(config, adapter: FakeTransport(entry.key));
      await expectLater(client.request('me'), throwsA(entry.value));
      client.close();
    }
    for (final entry in {
      DioExceptionType.connectionError: Failure.offline,
      DioExceptionType.receiveTimeout: Failure.timeout,
      DioExceptionType.badCertificate: Failure.transport,
    }.entries) {
      final client = ApiClient(
        config,
        adapter: FakeTransport(0, error: entry.key),
      );
      await expectLater(client.request('me'), throwsA(entry.value));
      client.close();
    }
  });
  test('pre-cancelled requests never reach the adapter', () async {
    final fake = FakeTransport(200);
    final client = ApiClient(config, adapter: fake);
    await expectLater(
      client.request('me', cancellation: CancelToken()..cancel()),
      throwsA(Failure.cancelled),
    );
    expect(fake.last, isNull);
    client.close();
  });
  test(
    'secure storage isolates environments using the plugin test backend',
    () async {
      FlutterSecureStorage.setMockInitialValues({});
      const plugin = FlutterSecureStorage();
      final a = SecureTokenStore(plugin, 'testing');
      final b = SecureTokenStore(plugin, 'development');
      await a.save('test-only');
      expect(await a.read(), 'test-only');
      expect(await b.read(), isNull);
      await a.clear();
      expect(await a.read(), isNull);
    },
  );
}
