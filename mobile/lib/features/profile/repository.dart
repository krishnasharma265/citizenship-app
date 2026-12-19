import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../auth/session.dart';
import '../learning/repository.dart';
import '../learning/state.dart';

const regions = [
  'AB',
  'BC',
  'MB',
  'NB',
  'NL',
  'NS',
  'NT',
  'NU',
  'ON',
  'PE',
  'QC',
  'SK',
  'YT',
];

class Account {
  Account(Json data)
    : id = data['id'] as String,
      locale = data['locale'] as String,
      region = data['region'] as String?,
      status = data['status'] as String,
      version = data['version'] as int;
  final String id, locale, status;
  final String? region;
  final int version;
}

typedef DeviceSession = ({String id, DateTime started, bool current});

abstract interface class ProfileRepository {
  Future<Account> load();
  Future<Account> edit(int version, String locale, String? region);
  Future<List<DeviceSession>> sessions();
  Future<void> revoke(List<DeviceSession> entries);
  Future<void> recover(String email);
  Future<void> delete(String password, String? otp);
}

class ApiProfile implements ProfileRepository {
  ApiProfile(this.session, this.client) : owner = session.activeGeneration;
  final Session session;
  final ApiClient client;
  final int? owner;
  void check() {
    if (owner == null || owner != session.activeGeneration) {
      throw Failure.unauthorized;
    }
  }

  @override
  Future<Account> load() async {
    check();
    return Account(await session.get('me') as Json);
  }

  @override
  Future<Account> edit(int version, String locale, String? region) async {
    check();
    return Account(await session.editProfile(version, locale, region) as Json);
  }

  @override
  Future<List<DeviceSession>> sessions() async {
    check();
    final list = await session.get('auth/sessions') as List;
    return [
      for (final j in list.cast<Json>())
        (
          id: j['id'] as String,
          started: DateTime.parse(j['created'] as String).toLocal(),
          current: j['id'] == session.sessionHint,
        ),
    ];
  }

  @override
  Future<void> revoke(List<DeviceSession> entries) async {
    for (final entry in [
      ...entries.where((e) => !e.current),
      ...entries.where((e) => e.current),
    ]) {
      check();
      await session.endSession(entry.id);
    }
  }

  @override
  Future<void> recover(String email) {
    check();
    return client.account(AccountAction.recovery, {'email': email});
  }

  @override
  Future<void> delete(String password, String? otp) {
    check();
    return session.deleteAccount(password, otp);
  }
}

final profileRepositoryProvider = Provider<ProfileRepository>((ref) {
  ref.watch(generationProvider);
  return ApiProfile(ref.watch(sessionProvider), ref.watch(clientProvider));
});
final accountProvider = FutureProvider.autoDispose<Account>(
  (ref) => ref.watch(profileRepositoryProvider).load(),
  retry: (_, _) => null,
);
final sessionsProvider = FutureProvider.autoDispose<List<DeviceSession>>(
  (ref) => ref.watch(profileRepositoryProvider).sessions(),
  retry: (_, _) => null,
);
