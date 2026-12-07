package pe.lumbre.citas

import android.app.Application
import pe.lumbre.citas.di.AppContainer

class LumbreApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        if (BuildConfig.DEBUG) {
            val preferences = getSharedPreferences("connection", MODE_PRIVATE)
            // Migra solo la antigua dirección incluida en el APK; conserva URLs personalizadas.
            val previous = preferences.getString("url", null)?.trim()?.trimEnd('/')
            if (previous == null || previous == "http://192.168.11.21:8000") {
                preferences.edit().putString("url", "http://127.0.0.1:8000").apply()
            }
        } else {
            // El APK publicado siempre usa el backend HTTPS configurado al compilar.
            getSharedPreferences("connection", MODE_PRIVATE).edit()
                .putString("url", BuildConfig.API_BASE_URL.trimEnd('/')).apply()
        }
    }

    var backendUrl: String
        get() = getSharedPreferences("connection", MODE_PRIVATE).getString("url", BuildConfig.API_BASE_URL)!!
        set(value) { getSharedPreferences("connection", MODE_PRIVATE).edit().putString("url", value.trim().trimEnd('/')).apply() }
    val container by lazy { AppContainer(this) { backendUrl } }
}
