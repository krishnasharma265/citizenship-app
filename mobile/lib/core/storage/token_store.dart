import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Only the rotating refresh secret is persisted. Access JWTs stay in memory.
abstract interface class TokenStore {
  Future<String?> read();
  Future<void> save(String value);
  Future<void> clear();
}

final class SecureTokenStore implements TokenStore {
  SecureTokenStore(this._storage, String environment)
    : _key = 'citizenpath.$environment.session';
  final FlutterSecureStorage _storage;
  final String _key;
  @override
  Future<String?> read() => _storage.read(key: _key);
  @override
  Future<void> save(String value) => _storage.write(key: _key, value: value);
  @override
  Future<void> clear() => _storage.delete(key: _key);
}
