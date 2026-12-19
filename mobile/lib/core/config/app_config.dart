enum Environment { development, testing, production }

final class AppConfig {
  AppConfig._(this.environment, this.origin, this.timeout);

  final Environment environment;
  final Uri origin;
  final Duration timeout;

  factory AppConfig.fromBuild() => AppConfig.parse(
    environment: const String.fromEnvironment(
      'APP_ENV',
      defaultValue: 'development',
    ),
    backend: const String.fromEnvironment('BACKEND_ORIGIN'),
    seconds: const String.fromEnvironment(
      'HTTP_TIMEOUT_SECONDS',
      defaultValue: '12',
    ),
    release: const bool.fromEnvironment('dart.vm.product'),
  );

  factory AppConfig.parse({
    required String environment,
    String backend = '',
    String seconds = '12',
    bool release = false,
  }) {
    final env = Environment.values
        .where((e) => e.name == environment)
        .firstOrNull;
    final timeout = int.tryParse(seconds);
    if (env == null ||
        (release && env != Environment.production) ||
        timeout == null ||
        timeout < 1 ||
        timeout > 60) {
      throw const FormatException('Invalid build configuration');
    }
    final value = backend.isEmpty && env != Environment.production
        ? 'http://localhost:8000'
        : backend;
    final uri = Uri.tryParse(value);
    if (uri == null ||
        !uri.hasAuthority ||
        uri.host.isEmpty ||
        uri.authority.contains('@') ||
        uri.hasQuery ||
        uri.hasFragment ||
        uri.port < 1 ||
        uri.port > 65535 ||
        (uri.path != '' && uri.path != '/') ||
        value.contains(RegExp(r'[\s\\]'))) {
      throw const FormatException('Invalid backend origin');
    }
    final local = const {
      'localhost',
      '127.0.0.1',
      '10.0.2.2',
      '::1',
    }.contains(uri.host);
    if (uri.scheme != 'https' &&
        !(env != Environment.production && local && uri.scheme == 'http')) {
      throw const FormatException('Transport not permitted');
    }
    return AppConfig._(env, Uri.parse(uri.origin), Duration(seconds: timeout));
  }
}
