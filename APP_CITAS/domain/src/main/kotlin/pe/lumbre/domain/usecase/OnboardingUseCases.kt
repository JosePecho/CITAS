package pe.lumbre.domain.usecase

import pe.lumbre.domain.model.OnboardingProfile
import pe.lumbre.domain.repository.ProfileRepository

class ValidateOnboardingStep {
    operator fun invoke(step: Int, profile: OnboardingProfile): Boolean = when (step) {
        0 -> if (profile.phoneRegistration) profile.contact.filter(Char::isDigit).length in 9..15
            else Regex("^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$").matches(profile.contact.trim())
        1 -> profile.firstName.trim().isNotEmpty() && profile.lastName.trim().isNotEmpty()
            && profile.firstName.length <= 100 && profile.lastName.length <= 100
            && profile.city.trim().isNotEmpty() && profile.city.length <= 100
        2 -> runCatching {
            java.time.Period.between(java.time.LocalDate.parse(profile.birthDate), java.time.LocalDate.now(java.time.ZoneOffset.UTC)).years in 18..120
        }.getOrDefault(false) && profile.gender in listOf("mujer", "hombre", "no_binario", "prefiero_no_decir")
        3 -> profile.biography.length <= 250 && profile.interests.distinct().size >= 2
        4 -> profile.minimumAge in 18..120 && profile.maximumAge in profile.minimumAge..120
            && profile.preference in listOf("mujer", "hombre", "ambos", "no_binario", "todos")
        5 -> profile.photos.size <= 6
        else -> false
    }
}
class ObserveOwnProfile(private val repository: ProfileRepository) {
    operator fun invoke() = repository.observeProfile()
}
class SaveOwnProfile(private val repository: ProfileRepository) {
    suspend operator fun invoke(profile: OnboardingProfile) {
        val validate = ValidateOnboardingStep()
        require((0..5).all { validate(it, profile) }) { "Completa los datos del perfil." }
        repository.saveProfile(profile.copy(firstName = profile.firstName.trim(), lastName = profile.lastName.trim(), completed = true))
    }
}
