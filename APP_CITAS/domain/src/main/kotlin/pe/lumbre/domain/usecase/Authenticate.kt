package pe.lumbre.domain.usecase

import pe.lumbre.domain.repository.AccountRepository

class AuthenticateGoogle(private val repository: AccountRepository) {
    suspend operator fun invoke(idToken: String, email: String): Boolean =
        repository.authenticateGoogle(idToken, email)
}

class EndSession(private val repository: AccountRepository) {
    suspend operator fun invoke(deleteAccount: Boolean) = repository.endSession(deleteAccount)
}

class Authenticate(private val repository: AccountRepository) {
    suspend operator fun invoke(email: String, password: String, register: Boolean): Boolean {
        require(email.isNotBlank()) { "Escribe tu correo." }
        require(password.length in (if (register) 12 else 1)..128) {
            "La contraseña debe tener entre 12 y 128 caracteres."
        }
        return repository.authenticate(email.trim(), password, register)
    }
}
