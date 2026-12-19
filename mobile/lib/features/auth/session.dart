import 'dart:convert';

import 'package:flutter/foundation.dart';

import '../../core/network/client.dart';
import '../../core/storage/token_store.dart';

enum SessionState {
  restoring,
  unavailable,
  signedOut,
  active,
  signingOut,
  locked,
}

class Session extends ChangeNotifier {
  Session(this._api, this._store);
  final ApiClient _api;
  final TokenStore _store;
  SessionState _state = SessionState.restoring;
  SessionState get state => _state;
  Failure? failure;
  Credentials? _current;
  Future<void>? _rotation;
  int _generation = 0;
  int? get activeGeneration =>
      state == SessionState.active ? _generation : null;
  bool _disposed = false;

  void _change(SessionState next, [Failure? error]) {
    _state = next;
    failure = error;
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }

  Future<void> restore() async {
    _change(SessionState.restoring);
    try {
      final secret = await _store.read();
      if (secret == null) {
        _change(SessionState.signedOut);
        return;
      }
      await _rotate(secret);
      _change(SessionState.active);
    } on Failure catch (e) {
      if (state == SessionState.restoring) _change(SessionState.unavailable, e);
    } catch (_) {
      _change(SessionState.unavailable, Failure.storage);
    }
  }

  Future<void> login(String email, String password) async {
    if (state != SessionState.signedOut) throw Failure.unauthorized;
    deletionAccepted = false;
    await _install(
      await _api.exchange(login: {'email': email, 'password': password}),
    );
    _change(SessionState.active);
  }

  Future<void> _install(Credentials next) async {
    try {
      await _store.save(next.refresh);
      _current = next;
    } catch (_) {
      await _erase(Failure.storage);
      try {
        await _api.revoke(next.access);
      } on Failure {
        // A failed secure write must never unlock the shell.
      }
      throw Failure.storage;
    }
  }

  Future<void> _erase([Failure? reason]) async {
    _generation++;
    _current = null;
    try {
      await _store.clear();
      _change(SessionState.signedOut, reason);
    } catch (_) {
      _change(SessionState.locked, Failure.storage);
    }
  }

  Future<void> _rotate(String secret) =>
      _rotation ??= _exchange(secret).whenComplete(() => _rotation = null);

  Future<void> _exchange(String secret) async {
    try {
      await _install(await _api.exchange(refresh: secret));
    } on Failure catch (e) {
      if (e == Failure.unauthorized && state != SessionState.signingOut) {
        await _erase(e);
      }
      rethrow;
    }
  }

  Credentials _active() {
    final credentials = _current;
    if (state != SessionState.active || credentials == null) {
      throw Failure.unauthorized;
    }
    return credentials;
  }

  // Retry authorized operations once after a 401 when replay is safe.
  // Late failures from an old access token reuse the completed rotation.
  Future<Object?> get(String resource, {Map<String, dynamic>? query}) =>
      _authorized(
        (token) => _api.authenticatedGet(resource, token, query: query),
      );

  Future<Object?> examWrite({
    String? id,
    int? position,
    int? version,
    Map<String, Object>? body,
    String? creationKey,
    bool timeoutOnly = false,
  }) => _authorized(
    (token) => _api.examWrite(
      token,
      id: id,
      position: position,
      version: version,
      body: body,
      creationKey: creationKey,
      timeoutOnly: timeoutOnly,
    ),
  );

  Future<void> complete(String revision) =>
      _authorized((token) => _api.complete(revision, token));

  // Creation has no idempotency contract. Even after a rejected bearer,
  // renew the credential but let the learner explicitly initiate a new POST.
  Future<Object?> practicePost(
    Map<String, Object> body, {
    String? submission,
  }) => _authorized(
    (token) => _api.practicePost(body, bearer: token, submission: submission),
    replay: submission != null,
  );

  Future<T> _authorized<T>(
    Future<T> Function(String) send, {
    bool replay = true,
  }) async {
    final generation = _generation;
    void checkSession() {
      if (generation != _generation || state != SessionState.active) {
        throw Failure.unauthorized;
      }
    }

    Future<T> read(Credentials credentials) async {
      final data = await send(credentials.access);
      checkSession();
      return data;
    }

    var issued = _active();
    if (!issued.expires.isAfter(
      DateTime.now().add(const Duration(seconds: 10)),
    )) {
      await _rotate(issued.refresh);
      checkSession();
      issued = _active();
    }
    try {
      return await read(issued);
    } on Failure catch (e) {
      if (e != Failure.unauthorized) rethrow;
      checkSession();
      if (identical(issued, _active())) await _rotate(issued.refresh);
      checkSession();
      if (!replay) throw Failure.unavailable;
      final retry = _active();
      try {
        return await read(retry);
      } on Failure catch (second) {
        if (second == Failure.unauthorized &&
            identical(retry, _current) &&
            state == SessionState.active) {
          await _erase(second);
        }
        rethrow;
      }
    }
  }

  Future<void> resume() async {
    if (state != SessionState.active) return;
    try {
      await get('me');
    } on Failure {
      // Revocation is handled by get. Connectivity failures preserve the session.
    }
  }

  // Display hint only. Authorization and session ownership stay on the server.
  String? get sessionHint {
    try {
      final parts = _current?.access.split('.');
      if (parts == null || parts.length != 3) return null;
      final claims = jsonDecode(
        utf8.decode(base64Url.decode(base64Url.normalize(parts[1]))),
      );
      return claims is Map && claims['sid'] is String
          ? claims['sid'] as String
          : null;
    } on FormatException {
      return null;
    }
  }

  Future<Object?> editProfile(int version, String locale, String? region) =>
      _authorized((token) => _api.editProfile(token, version, locale, region));
  Future<void> endSession(String id) async {
    final owner = activeGeneration;
    final hint = sessionHint;
    await _authorized((token) => _api.revokeSession(token, id));
    if (owner != activeGeneration) return;
    if (id == hint) {
      await _endLocal();
    } else if (hint == null) {
      await get('me');
    }
  }

  bool _deleting = false;
  bool deletionAccepted = false;
  Future<void> deleteAccount(String password, String? otp) async {
    final owner = activeGeneration;
    if (owner == null) throw Failure.unauthorized;
    if (_deleting) throw Failure.conflict;
    _deleting = true;
    try {
      final issued = _active();
      if (!issued.expires.isAfter(
        DateTime.now().add(const Duration(seconds: 10)),
      )) {
        await _rotate(issued.refresh);
        if (owner != activeGeneration) throw Failure.unauthorized;
      }
      await _deleteWithProof(owner, password, otp);
    } finally {
      _deleting = false;
    }
  }

  Future<void> _deleteWithProof(int owner, String password, String? otp) async {
    // A 401 may mean incorrect fresh proof. Never replay a deletion.
    try {
      await _api.closeAccount(_active().access, password, otp);
    } on Failure catch (e) {
      if (owner != activeGeneration) throw Failure.unauthorized;
      if (e == Failure.unauthorized) {
        await get('me');
        throw Failure.invalid;
      }
      rethrow;
    }
    if (owner == activeGeneration) {
      deletionAccepted = true;
      await _endLocal();
    }
  }

  Future<void> _endLocal() async {
    _change(SessionState.signingOut);
    try {
      await _rotation;
    } on Failure {
      // Revocation already succeeded. Drain any pending secure-store write.
    } finally {
      await _erase();
    }
  }

  Future<void> logout() async {
    if (state == SessionState.signingOut) return;
    _change(SessionState.signingOut);
    Failure? warning;
    try {
      await _rotation;
      final issued = _current;
      if (issued != null) {
        if (!issued.expires.isAfter(DateTime.now())) {
          await _rotate(issued.refresh);
        }
        try {
          await _api.revoke(_current!.access);
        } on Failure catch (error) {
          if (error != Failure.unauthorized || !identical(issued, _current)) {
            rethrow;
          }
          // The access token may expire while acquiring the logout context.
          await _rotate(issued.refresh);
          await _api.revoke(_current!.access);
        }
      } else {
        warning = Failure.offline;
      }
    } on Failure catch (e) {
      if (e != Failure.unauthorized) warning = e;
    } finally {
      await _erase(warning);
    }
  }
}
