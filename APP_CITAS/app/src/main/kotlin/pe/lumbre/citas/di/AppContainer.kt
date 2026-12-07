package pe.lumbre.citas.di

import pe.lumbre.domain.repository.DatingRepository
import pe.lumbre.domain.usecase.*
import java.io.File
import android.content.Context
import android.graphics.BitmapFactory
import android.graphics.Bitmap
import android.net.Uri
import android.util.Base64
import java.io.ByteArrayOutputStream
import com.google.firebase.auth.FirebaseAuth
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import androidx.credentials.CredentialManager
import androidx.credentials.ClearCredentialStateRequest
import pe.lumbre.data.remote.ApiProfileRepository
import pe.lumbre.data.remote.ApiClient
import pe.lumbre.data.remote.ApiDatingRepository
import pe.lumbre.citas.data.FirebaseMessageSource

/** Punto de composición: casos de uso y adaptadores HTTP comparten la sesión. */
class AppContainer(private val context: Context, backendUrl: () -> String) {
    private val client = ApiClient(backendUrl)
    private val repository = ApiDatingRepository(client, FirebaseMessageSource(client))
    val refreshDating = RefreshDating(repository)
    val observeProfiles = ObserveProfiles(repository)
    val observeMatches = ObserveMatches(repository)
    val observeMessages = ObserveMessages(repository)
    val reactToProfile = ReactToProfile(repository)
    val sendMessage = SendMessage(repository)
    val sendMessageImage = SendMessageImage(repository)
    val reactToMessage = ReactToMessage(repository)
    val closeMatch = CloseMatch(repository)
    val blockMatch = BlockMatch(repository)
    fun photo(path: String): ByteArray = client.photo(path)
    fun messageImage(path: String): ByteArray = client.messageImage(path)
    fun encodeChatPhoto(uri: Uri): String {
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, bounds) }
        val options = BitmapFactory.Options().apply { inSampleSize = (maxOf(bounds.outWidth, bounds.outHeight) / 1280).coerceAtLeast(1) }
        val bitmap = context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, options) }
            ?: error("No se pudo leer la foto seleccionada.")
        try {
            val output = ByteArrayOutputStream()
            var quality = 85
            do {
                output.reset()
                bitmap.compress(Bitmap.CompressFormat.JPEG, quality, output)
                quality -= 10
            } while (output.size() > 1_900_000 && quality >= 45)
            require(output.size() <= 2_000_000) { "La foto es demasiado grande para enviarla." }
            return Base64.encodeToString(output.toByteArray(), Base64.NO_WRAP)
        } finally { bitmap.recycle() }
    }
    private val profileRepository = ApiProfileRepository(client, onSessionEnded = {
        repository.clearSession()
        withContext(Dispatchers.Main) { FirebaseAuth.getInstance().signOut() }
        try { CredentialManager.create(context).clearCredentialState(ClearCredentialStateRequest()) }
        catch(error: androidx.credentials.exceptions.ClearCredentialException) { /* Session is already revoked. */ }
    }) { uri ->
        val parsed = Uri.parse(uri)
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        context.contentResolver.openInputStream(parsed)?.use { BitmapFactory.decodeStream(it, null, bounds) }
        val options = BitmapFactory.Options().apply { inSampleSize = (maxOf(bounds.outWidth, bounds.outHeight) / 1280).coerceAtLeast(1) }
        val bitmap = context.contentResolver.openInputStream(parsed)?.use { BitmapFactory.decodeStream(it, null, options) }
            ?: error("No se pudo leer la foto. Selecciónala nuevamente.")
        try {
            val output = ByteArrayOutputStream()
            bitmap.compress(Bitmap.CompressFormat.JPEG, 85, output)
            require(output.size() <= 2_000_000) { "La foto es demasiado grande." }
            Base64.encodeToString(output.toByteArray(), Base64.NO_WRAP)
        } finally { bitmap.recycle() }
    }
    val authenticate = Authenticate(profileRepository)
    val authenticateGoogle = AuthenticateGoogle(profileRepository)
    val endSession = EndSession(profileRepository)
    val observeOwnProfile = ObserveOwnProfile(profileRepository)
    val saveOwnProfile = SaveOwnProfile(profileRepository)
}
