package ca.citizenpath.citizenpath

import android.content.Intent
import android.net.Uri
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        val preferences = getSharedPreferences("display", MODE_PRIVATE)
        val keys = setOf("theme", "locale", "bold")
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "ca.citizenpath/settings")
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "read" -> result.success(preferences.all.filterKeys { it in keys })
                    "save" -> {
                        val key = call.argument<String>("key")
                        val value = call.argument<String>("value")
                        if (key != null && key in keys && value != null) {
                            preferences.edit().putString(key, value).apply()
                            result.success(true)
                        } else result.success(false)
                    }
                    "official" -> {
                        val url = Uri.parse(call.arguments as String)
                        val hosts = setOf("www.canada.ca", "laws-lois.justice.gc.ca",
                            "ircc.canada.ca", "www.ircc.canada.ca")
                        if (url.scheme == "https" && url.encodedAuthority in hosts) {
                            result.success(runCatching {
                                startActivity(Intent(Intent.ACTION_VIEW, url).addCategory(Intent.CATEGORY_BROWSABLE))
                            }.isSuccess)
                        } else result.success(false)
                    }
                    else -> result.notImplemented()
                }
            }
    }
}
