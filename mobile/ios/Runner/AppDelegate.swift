import Flutter
import UIKit

@main
@objc class AppDelegate: FlutterAppDelegate, FlutterImplicitEngineDelegate {
  override func application(
    _ application: UIApplication,
    didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
  ) -> Bool {
    return super.application(application, didFinishLaunchingWithOptions: launchOptions)
  }

  func didInitializeImplicitFlutterEngine(_ engineBridge: FlutterImplicitEngineBridge) {
    GeneratedPluginRegistrant.register(with: engineBridge.pluginRegistry)
    guard let registrar = engineBridge.pluginRegistry.registrar(forPlugin: "CitizenPathSettings") else { return }
    let channel = FlutterMethodChannel(name: "ca.citizenpath/settings", binaryMessenger: registrar.messenger())
    channel.setMethodCallHandler { call, result in
      let defaults = UserDefaults.standard
      let keys = ["theme", "locale", "bold"]
      switch call.method {
      case "read":
        var settings: [String: String] = [:]
        for key in keys { settings[key] = defaults.string(forKey: "display." + key) }
        result(settings)
      case "save":
        guard let input = call.arguments as? [String: String],
              let key = input["key"], keys.contains(key), let value = input["value"]
        else { result(false); return }
        defaults.set(value, forKey: "display." + key)
        result(true)
      case "official":
        let hosts = ["www.canada.ca", "laws-lois.justice.gc.ca", "ircc.canada.ca", "www.ircc.canada.ca"]
        guard let raw = call.arguments as? String, let url = URL(string: raw),
              url.scheme == "https", let host = url.host, hosts.contains(host),
              url.port == nil, url.user == nil, url.password == nil
        else { result(false); return }
        UIApplication.shared.open(url, options: [:]) { result($0) }
      default:
        result(FlutterMethodNotImplemented)
      }
    }
  }
}
