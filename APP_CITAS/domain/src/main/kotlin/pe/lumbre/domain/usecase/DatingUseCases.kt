package pe.lumbre.domain.usecase

import pe.lumbre.domain.model.Reaction
import pe.lumbre.domain.repository.DatingRepository

class RefreshDating(private val repository: DatingRepository) {
    suspend operator fun invoke(radius: Int = 10) = repository.refresh(radius)
}

class ObserveProfiles(private val repository: DatingRepository) {
    operator fun invoke() = repository.observeProfiles()
}
class ObserveMatches(private val repository: DatingRepository) {
    operator fun invoke() = repository.observeMatches()
}
class ObserveMessages(private val repository: DatingRepository) {
    operator fun invoke(matchId: Long) = repository.observeMessages(matchId)
}
class ReactToProfile(private val repository: DatingRepository) {
    suspend operator fun invoke(profileId: Long, reaction: Reaction) = repository.react(profileId, reaction)
}
class SendMessage(private val repository: DatingRepository) {
    suspend operator fun invoke(matchId: Long, text: String) {
        val normalized = text.trim()
        require(normalized.isNotEmpty()) { "Escribe un mensaje antes de enviarlo." }
        require(normalized.length <= 2000) { "El mensaje no puede superar los 2000 caracteres." }
        repository.sendMessage(matchId, normalized)
    }
}
class SendMessageImage(private val repository: DatingRepository) {
    suspend operator fun invoke(matchId: Long, imageBase64: String, caption: String = "Foto") {
        require(imageBase64.isNotBlank()) { "Selecciona una foto." }
        repository.sendImage(matchId, imageBase64, caption.trim().ifBlank { "Foto" })
    }
}
class ReactToMessage(private val repository: DatingRepository) {
    suspend operator fun invoke(matchId: Long, messageId: Long, reaction: pe.lumbre.domain.model.MessageReaction?) =
        repository.reactToMessage(matchId, messageId, reaction)
}
class CloseMatch(private val repository: DatingRepository) {
    suspend operator fun invoke(matchId: Long) = repository.closeMatch(matchId)
}
class BlockMatch(private val repository: DatingRepository) {
    suspend operator fun invoke(matchId: Long) = repository.blockMatch(matchId)
}
