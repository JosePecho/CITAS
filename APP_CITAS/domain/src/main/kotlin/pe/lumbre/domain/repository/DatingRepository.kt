package pe.lumbre.domain.repository

import kotlinx.coroutines.flow.Flow
import pe.lumbre.domain.model.*

interface DatingRepository {
    suspend fun refresh(radius: Int = 10) {}
    fun observeProfiles(): Flow<List<Profile>>
    fun observeMatches(): Flow<List<Match>>
    fun observeMessages(matchId: Long): Flow<List<Message>>
    suspend fun react(profileId: Long, reaction: Reaction): ReactionResult
    suspend fun sendMessage(matchId: Long, text: String)
    suspend fun sendImage(matchId: Long, imageBase64: String, caption: String) {
        error("El envío de fotos no está disponible en este repositorio.")
    }
    suspend fun reactToMessage(matchId: Long, messageId: Long, reaction: MessageReaction?) {}
    suspend fun closeMatch(matchId: Long)
    suspend fun blockMatch(matchId: Long)
}
