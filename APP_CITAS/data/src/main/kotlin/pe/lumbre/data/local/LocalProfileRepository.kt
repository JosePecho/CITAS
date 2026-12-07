package pe.lumbre.data.local

import java.io.File
import java.util.Properties
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import pe.lumbre.domain.model.OnboardingProfile
import pe.lumbre.domain.repository.ProfileRepository

/** Persistencia local de la vista de prueba; no registra cuentas en el servidor. */
class LocalProfileRepository(private val file: File) : ProfileRepository {
    private val mutex = Mutex()
    private val profile = MutableStateFlow(read())
    override fun observeProfile(): Flow<OnboardingProfile> = profile.asStateFlow()
    override suspend fun saveProfile(profile: OnboardingProfile) = withContext(Dispatchers.IO) {
        mutex.withLock {
            val values = Properties().apply {
                setProperty("contact", profile.contact); setProperty("phone", profile.phoneRegistration.toString())
                setProperty("name", profile.firstName); setProperty("surname", profile.lastName)
                setProperty("age", profile.age.toString()); setProperty("gender", profile.gender)
                setProperty("biography", profile.biography); setProperty("interests", profile.interests.joinToString("|"))
                setProperty("preference", profile.preference); setProperty("min", profile.minimumAge.toString())
                setProperty("max", profile.maximumAge.toString()); setProperty("photos", profile.photos.joinToString("|"))
                setProperty("completed", profile.completed.toString())
            }
            val temporary = File(file.parentFile, file.name + ".tmp")
            temporary.outputStream().use { values.store(it, "Lumbre local prototype") }
            java.nio.file.Files.move(temporary.toPath(), file.toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING)
            this@LocalProfileRepository.profile.value = profile
        }
    }
    private fun read(): OnboardingProfile {
        if (!file.exists()) return OnboardingProfile()
        return runCatching {
            val p = Properties().apply { file.inputStream().use { load(it) } }
            OnboardingProfile(
                contact = p.getProperty("contact", ""), phoneRegistration = p.getProperty("phone").toBoolean(),
                firstName = p.getProperty("name", ""), lastName = p.getProperty("surname", ""),
                age = p.getProperty("age")?.toIntOrNull() ?: 28, gender = p.getProperty("gender", ""),
                biography = p.getProperty("biography", ""), interests = p.getProperty("interests", "").split('|').filter { it.isNotBlank() },
                preference = p.getProperty("preference", "ambos"), minimumAge = p.getProperty("min")?.toIntOrNull() ?: 24,
                maximumAge = p.getProperty("max")?.toIntOrNull() ?: 38,
                photos = p.getProperty("photos", "").split('|').filter { it.isNotBlank() }, completed = p.getProperty("completed").toBoolean(),
            )
        }.getOrDefault(OnboardingProfile())
    }
}
