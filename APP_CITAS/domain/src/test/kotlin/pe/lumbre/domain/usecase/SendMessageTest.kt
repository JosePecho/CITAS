package pe.lumbre.domain.usecase

import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.test.runTest
import org.junit.Assert.*
import org.junit.Test
import pe.lumbre.domain.model.*
import pe.lumbre.domain.repository.DatingRepository

class SendMessageTest {
    private class RecordingRepository : DatingRepository {
        var sent: String? = null
        override fun observeProfiles() = flowOf(emptyList<Profile>())
        override fun observeMatches() = flowOf(emptyList<Match>())
        override fun observeMessages(matchId: Long) = flowOf(emptyList<Message>())
        override suspend fun react(profileId: Long, reaction: Reaction) = ReactionResult.Recorded
        override suspend fun sendMessage(matchId: Long, text: String) { sent = text }
        override suspend fun closeMatch(matchId: Long) = Unit
        override suspend fun blockMatch(matchId: Long) = Unit
    }

    @Test fun `rechaza texto vacio y excesivo antes de acceder al repositorio`() = runTest {
        for (text in listOf("   ", "x".repeat(2001))) {
            val repository = RecordingRepository()
            try {
                SendMessage(repository)(1, text)
                fail("Debe rechazar el mensaje")
            } catch (_: IllegalArgumentException) { }
            assertNull(repository.sent)
        }
    }

    @Test fun `normaliza espacios y acepta el limite`() = runTest {
        val repository = RecordingRepository()
        SendMessage(repository)(1, "  hola  ")
        assertEquals("hola", repository.sent)
        SendMessage(repository)(1, "x".repeat(2000))
        assertEquals(2000, repository.sent?.length)
    }
}
