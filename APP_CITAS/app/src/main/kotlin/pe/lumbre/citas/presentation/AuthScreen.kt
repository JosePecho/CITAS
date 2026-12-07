package pe.lumbre.citas.presentation

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import pe.lumbre.citas.BuildConfig
import pe.lumbre.citas.LumbreApplication

@Composable
fun AuthScreen(register: Boolean, busy: Boolean, back: () -> Unit, google: (String, String) -> Unit, submit: (String, String) -> Unit) {
    var email by remember { mutableStateOf("") }
    // La contraseña no se persiste ni se incluye en SavedState.
    var password by remember { mutableStateOf("") }
    val application = LocalContext.current.applicationContext as LumbreApplication
    var url by remember { mutableStateOf(application.backendUrl) }
    var error by remember { mutableStateOf<String?>(null) }
    Column(Modifier.fillMaxSize().imePadding().verticalScroll(rememberScrollState()).padding(24.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
        TextButton(back, enabled = !busy) { Text("Atrás") }
        Brand()
        Text(if (register) "Crea tu cuenta" else "Inicia sesión", style = MaterialTheme.typography.headlineMedium)
        OnboardField("Correo", email, { email = it }, "tu@correo.com", keyboardType = androidx.compose.ui.text.input.KeyboardType.Email)
        OutlinedTextField(password, { password = it }, label = { Text("Contraseña") },
            visualTransformation = PasswordVisualTransformation(), singleLine = true, modifier = Modifier.fillMaxWidth(), enabled = !busy)
        if (register) Text("Usa entre 12 y 128 caracteres.", color = Muted)
        if (BuildConfig.DEBUG) {
            OnboardField("Dirección del backend", url, { url = it }, "http://127.0.0.1:8000")
            Text("Wi-Fi: dirección de la PC. USB: http://127.0.0.1:8000. Emulador: http://10.0.2.2:8000.", color = Muted)
        }
        error?.let { Text(it, color = Coral) }
        GoogleLoginButton(!busy, { token, mail -> application.backendUrl=url; google(token,mail) }, Modifier.fillMaxWidth())
        PrimaryButton(if (busy) "Conectando…" else if (register) "Registrarme" else "Entrar", {
            val valid = runCatching {
                val uri = java.net.URI(url.trim())
                uri.host != null && uri.scheme in (if (BuildConfig.DEBUG) listOf("http", "https") else listOf("https")) && uri.rawUserInfo == null
            }.getOrDefault(false)
            if (!valid) error = "Escribe una dirección válida del backend."
            else {
                error = null
                application.backendUrl = url
                submit(email, password)
            }
        }, enabled = !busy && email.isNotBlank() && password.isNotBlank())
    }
}
