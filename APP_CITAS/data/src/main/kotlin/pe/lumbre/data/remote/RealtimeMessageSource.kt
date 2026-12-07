package pe.lumbre.data.remote

import kotlinx.coroutines.flow.Flow
import pe.lumbre.domain.model.Message

interface RealtimeMessageSource {
    fun observe(matchId: Long, fallback: () -> Flow<List<Message>>): Flow<List<Message>>
}
