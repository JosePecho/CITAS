package pe.lumbre.domain.model

data class OnboardingProfile(
    val contact: String = "",
    val phoneRegistration: Boolean = false,
    val firstName: String = "",
    val lastName: String = "",
    val age: Int = 28,
    val gender: String = "",
    val biography: String = "",
    val interests: List<String> = emptyList(),
    val preference: String = "ambos",
    val minimumAge: Int = 24,
    val maximumAge: Int = 38,
    val photos: List<String> = emptyList(),
    val completed: Boolean = false,
    val birthDate: String = "",
    val city: String = "",
    val completionPercentage: Int = 0,
)
