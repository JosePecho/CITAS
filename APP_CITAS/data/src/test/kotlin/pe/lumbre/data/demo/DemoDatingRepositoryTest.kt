package pe.lumbre.data.demo

import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.runTest
import org.junit.Assert.*
import org.junit.Test
import pe.lumbre.domain.model.*
import pe.lumbre.domain.usecase.SendMessage

class DemoDatingRepositoryTest {
    @Test fun `like unilateral no crea match y like mutuo si`() = runTest {
        val repository = DemoDatingRepository()
        assertEquals(ReactionResult.Recorded, repository.react(2, Reaction.LIKE))
        assertTrue(repository.observeMatches().first().isEmpty())
        assertTrue(repository.react(1, Reaction.LIKE) is ReactionResult.Matched)
        assertEquals(1, repository.observeMatches().first().size)
        assertFalse(repository.observeProfiles().first().any { it.id == 1L || it.id == 2L })
    }

    @Test fun `pasar un perfil con like entrante no crea match`() = runTest {
        val repository = DemoDatingRepository()
        repository.react(1, Reaction.DISLIKE)
        assertTrue(repository.observeMatches().first().isEmpty())
    }

    @Test fun `mensajes aislados por match y bloqueo impide enviar`() = runTest {
        val repository = DemoDatingRepository()
        repository.react(1, Reaction.LIKE)
        repository.react(3, Reaction.LIKE)
        SendMessage(repository)(1, "  Hola  ")
        assertEquals("Hola", repository.observeMessages(1).first().single().text)
        assertTrue(repository.observeMessages(3).first().isEmpty())
        repository.blockMatch(1)
        try {
            SendMessage(repository)(1, "No debe enviarse")
            fail("Un match bloqueado no debe admitir mensajes")
        } catch (_: IllegalStateException) { }
        assertEquals(1, repository.observeMessages(1).first().size)
    }

    @Test fun `cerrar un match mantiene historial y prohibe mensajes`() = runTest {
        val repository = DemoDatingRepository()
        repository.react(1, Reaction.LIKE)
        repository.sendMessage(1, "Historial")
        repository.closeMatch(1)
        assertEquals(MatchStatus.CLOSED, repository.observeMatches().first().single().status)
        try {
            repository.sendMessage(1, "No")
            fail("Match cerrado")
        } catch (_: IllegalStateException) { }
        assertEquals("Historial", repository.observeMessages(1).first().single().text)
    }

    @Test fun `reaccion repetida no duplica matches`() = runTest {
        val repository = DemoDatingRepository()
        repository.react(1, Reaction.LIKE)
        try {
            repository.react(1, Reaction.LIKE)
            fail("Perfil ya procesado")
        } catch (_: IllegalStateException) { }
        assertEquals(1, repository.observeMatches().first().size)
    }
}
