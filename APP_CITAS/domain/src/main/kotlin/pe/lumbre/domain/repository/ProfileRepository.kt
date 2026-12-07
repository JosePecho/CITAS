package pe.lumbre.domain.repository

import kotlinx.coroutines.flow.Flow
import pe.lumbre.domain.model.OnboardingProfile

interface ProfileRepository {
    fun observeProfile(): Flow<OnboardingProfile>
    suspend fun saveProfile(profile: OnboardingProfile)
}
