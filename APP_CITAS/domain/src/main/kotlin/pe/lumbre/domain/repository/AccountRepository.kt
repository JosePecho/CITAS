package pe.lumbre.domain.repository

interface AccountRepository {
    suspend fun authenticate(email: String, password: String, register: Boolean): Boolean
    suspend fun endSession(deleteAccount: Boolean)
    suspend fun authenticateGoogle(idToken: String, email: String): Boolean
}
