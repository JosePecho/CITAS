package pe.lumbre.citas.presentation

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.credentials.*
import androidx.credentials.exceptions.GetCredentialCancellationException
import com.google.android.libraries.identity.googleid.GetSignInWithGoogleOption
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.GoogleAuthProvider
import com.google.android.gms.tasks.Task
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

@Composable
fun GoogleLoginButton(enabled: Boolean, onToken: (String, String) -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var working by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    OutlinedButton({
        if (!working && enabled) scope.launch {
            working = true
            error = null
            try {
                val resource = context.resources.getIdentifier("default_web_client_id", "string", context.packageName)
                check(resource != 0) { "Falta actualizar la configuración de Google en Firebase." }
                val option = GetSignInWithGoogleOption.Builder(context.getString(resource)).build()
                val request = GetCredentialRequest.Builder().addCredentialOption(option).build()
                val result = CredentialManager.create(context).getCredential(context, request)
                val credential = result.credential as? CustomCredential ?: error("Google no devolvió una credencial válida.")
                val token = GoogleIdTokenCredential.createFrom(credential.data).idToken
                val auth = FirebaseAuth.getInstance()
                val user = auth.signInWithCredential(GoogleAuthProvider.getCredential(token, null)).awaitGoogle().user
                    ?: error("No se pudo iniciar sesión con Google.")
                val firebaseToken = user.getIdToken(true).awaitGoogle().token ?: error("Google no devolvió una sesión válida.")
                onToken(firebaseToken, user.email.orEmpty())
            } catch (cancelled: GetCredentialCancellationException) { /* User closed the account picker. */ }
            catch (cancelled: CancellationException) { throw cancelled }
            catch (failure: Exception) { error = failure.message ?: "No se pudo iniciar sesión con Google. Inténtalo nuevamente." }
            finally { working = false }
        }
    }, modifier=modifier, enabled=enabled && !working) {
        Text(if(working) "Conectando con Google…" else "Continuar con Google")
    }
    if(error != null) AlertDialog(onDismissRequest={error=null}, title={Text("Acceso con Google")}, text={Text(error.orEmpty())}, confirmButton={TextButton({error=null}){Text("Entendido")}})
}

private suspend fun <T> Task<T>.awaitGoogle(): T = suspendCancellableCoroutine { continuation ->
    addOnCompleteListener { task ->
        if(continuation.isActive) {
            if(task.isSuccessful) continuation.resume(task.result)
            else continuation.resumeWithException(task.exception ?: IllegalStateException("No se pudo verificar Google."))
        }
    }
}
