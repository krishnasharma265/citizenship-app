import 'package:flutter/services.dart';

const platformChannel = MethodChannel('ca.citizenpath/settings');

/// Device-wide presentation settings are independent of learner credentials.
class DisplayStore {
  DisplayStore(this.values, {this.failed = false});
  final Map<String, String> values;
  final bool failed;
  static Future<DisplayStore> load() async {
    try {
      return DisplayStore(
        await platformChannel.invokeMapMethod<String, String>('read') ?? {},
      );
    } on PlatformException {
      return DisplayStore({}, failed: true);
    } on MissingPluginException {
      return DisplayStore({}, failed: true);
    }
  }

  Future<void> save(String key, String value) async {
    values[key] = value;
    if (await platformChannel.invokeMethod<bool>('save', {
          'key': key,
          'value': value,
        }) !=
        true) {
      throw StateError('settings');
    }
  }
}
