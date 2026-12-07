package pe.lumbre.data.remote

import java.net.HttpURLConnection
import java.net.URI
import java.io.IOException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import pe.lumbre.domain.model.OnboardingProfile
import pe.lumbre.domain.repository.AccountRepository
import pe.lumbre.domain.repository.ProfileRepository

/** Adaptador HTTP. El token vive en memoria y nunca se guarda junto a un perfil. */
class ApiProfileRepository(private val client: ApiClient, private val onSessionEnded: suspend () -> Unit = {}, private val encodePhoto: (String) -> String = { error("No se pudo leer la foto") }) : ProfileRepository, AccountRepository {
    private val profile = MutableStateFlow(OnboardingProfile())
    private var contact: String = ""
    override fun observeProfile(): Flow<OnboardingProfile> = profile.asStateFlow()

    override suspend fun endSession(deleteAccount: Boolean) = withContext(Dispatchers.IO) {
        if (deleteAccount) request("DELETE", "/cuenta") else request("POST", "/auth/logout")
        client.token = null
        contact = ""
        profile.value = OnboardingProfile()
        onSessionEnded()
    }

    override suspend fun authenticateGoogle(idToken: String, email: String): Boolean = withContext(Dispatchers.IO) {
        val body = JSONObject().put("id_token", idToken)
        val login = JSONObject(request("POST", "/auth/google", body, authenticated = false))
        client.token = login.getString("access_token")
        contact = email
        profile.value = OnboardingProfile(contact=email)
        try { profile.value = decode(JSONObject(request("GET", "/perfil"))) }
        catch(error: ApiException) { if(error.status != 404) { client.token=null; throw error } }
        profile.value.completed
    }

    override suspend fun authenticate(email: String, password: String, register: Boolean) = withContext(Dispatchers.IO) {
        val body = JSONObject().put("correo", email).put("contrasena", password)
        if (register) request("POST", "/auth/registro", body, authenticated = false)
        val login = JSONObject(request("POST", "/auth/login", body, authenticated = false))
        client.token = login.getString("access_token")
        contact = email
        profile.value = OnboardingProfile(contact = email)
        try {
            profile.value = decode(JSONObject(request("GET", "/perfil")))
        } catch (error: ApiException) {
            if (error.status != 404) {
                client.token = null
                throw error
            }
        }
        profile.value.completed
    }

    override suspend fun saveProfile(profile: OnboardingProfile) = withContext(Dispatchers.IO) {
        require(!profile.phoneRegistration) { "El registro por teléfono todavía no está disponible." }
        val catalog = JSONArray(request("GET", "/intereses", authenticated = false))
        val ids = mutableMapOf<String, Int>()
        for (index in 0 until catalog.length()) {
            val item = catalog.getJSONObject(index)
            ids[item.getString("nombre")] = item.getInt("id")
        }
        val selected = profile.interests.map { ids[it] ?: error("El interés $it no está disponible en el servidor.") }
        val body = JSONObject().put("nombre", profile.firstName).put("apellido", profile.lastName)
            .put("fecha_nacimiento", profile.birthDate).put("identidad_genero", profile.gender)
            .put("vibra_biografia", profile.biography).put("intereses", JSONArray(selected))
            .put("ciudad", profile.city.ifBlank { null })
            .put("preferencia_genero", profile.preference).put("edad_minima", profile.minimumAge)
            .put("edad_maxima", profile.maximumAge).put("cuenta_completada", profile.completed)
        request("PUT", "/perfil", body)
        val images = profile.photos.map { if (it.startsWith("/fotos/")) it else encodePhoto(it) }
        request("PUT", "/perfil/fotos", JSONObject().put("fotos", JSONArray(images)))
        this@ApiProfileRepository.profile.value = decode(JSONObject(request("GET", "/perfil")))
    }

    private fun decode(value: JSONObject): OnboardingProfile {
        val interests = value.getJSONArray("intereses")
        return OnboardingProfile(
            contact = value.optString("correo_electronico", contact),
            firstName = value.getString("nombre"), lastName = value.getString("apellido"),
            age = value.getInt("edad_actual"), gender = value.getString("identidad_genero"),
            birthDate = value.getString("fecha_nacimiento"),
            biography = if (value.isNull("vibra_biografia")) "" else value.getString("vibra_biografia"),
            interests = (0 until interests.length()).map { interests.getJSONObject(it).getString("nombre") },
            preference = value.optString("preferencia_genero", "todos"),
            minimumAge = value.optInt("edad_minima", 18), maximumAge = value.optInt("edad_maxima", 70),
            completed = value.optInt("cuenta_completada", 0) == 1,
            city = if (value.isNull("ciudad")) "" else value.getString("ciudad"),
            completionPercentage = value.optInt("porcentaje_completado", 0),
            photos = value.optJSONArray("fotos")?.let { items -> (0 until items.length()).map { items.getString(it) } } ?: emptyList(),
        )
    }

    private fun request(method: String, path: String, body: JSONObject? = null, authenticated: Boolean = true): String {
        return client.request(method, path, body, authenticated)
    }
}
