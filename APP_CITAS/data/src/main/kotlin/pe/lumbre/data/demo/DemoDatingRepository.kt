package pe.lumbre.data.demo

import kotlinx.coroutines.flow.*
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import pe.lumbre.domain.model.*
import pe.lumbre.domain.repository.DatingRepository

/** Datos ficticios en memoria. El backend deberá resolver los matches reales. */
class DemoDatingRepository : DatingRepository {
    private val mutex = Mutex()
    private val profiles = MutableStateFlow(listOf(
        Profile(1, "Valentina", 26, "Miraflores, Lima", "Café sin prisa, paseos con mi perro y una buena conversación.", listOf("Café", "Mascotas", "Libros")),
        Profile(2, "Mateo", 29, "Barranco, Lima", "Siempre buscando una nueva ruta y música para acompañarla.", listOf("Viajes", "Música", "Paseos"), distanceKm = 6),
        Profile(3, "Camila", 27, "San Isidro, Lima", "Me gustan las películas que dan para hablar y cocinar los domingos.", listOf("Cine", "Cocina", "Escapadas")),
        Profile(4, "Andrés", 25, "Surco, Lima", "Si me hablas de fútbol, ya tenemos algo en común.", listOf("Fútbol", "Cine", "Podcasts"), distanceKm = 8),
        Profile(5, "Sofía", 26, "Pueblo Libre, Lima", "Una escapada, un buen libro y tiempo para conversar.", listOf("Libros", "Viajes", "Café"), distanceKm = 18),
        Profile(6, "Diego", 30, "La Molina, Lima", "Siempre tengo una canción para compartir.", listOf("Música", "Cocina", "Paseos"), distanceKm = 26),
        Profile(7, "Lucía", 24, "Barranco, Lima", "Me pierdo entre librerías y cafés con encanto.", listOf("Libros", "Café", "Cine"), distanceKm = 6),
    ))
    private val matches = MutableStateFlow<List<Match>>(emptyList())
    private val messages = MutableStateFlow<List<Message>>(emptyList())
    private var nextMessageId = 1L
    // Estas personas ficticias ya dieron like: no todo like es un match.
    private val incomingLikes = setOf(1L, 3L)

    override fun observeProfiles(): Flow<List<Profile>> = profiles.asStateFlow()
    override fun observeMatches(): Flow<List<Match>> = matches.asStateFlow()
    override fun observeMessages(matchId: Long): Flow<List<Message>> = messages
        .map { list -> list.filter { it.matchId == matchId } }.distinctUntilChanged()

    override suspend fun react(profileId: Long, reaction: Reaction): ReactionResult = mutex.withLock {
        val profile = profiles.value.firstOrNull { it.id == profileId }
            ?: error("Este perfil ya no está disponible.")
        profiles.value = profiles.value.filterNot { it.id == profileId }
        if (reaction == Reaction.LIKE && profileId in incomingLikes) {
            val match = Match(profileId, profile)
            matches.value = matches.value + match
            ReactionResult.Matched(match)
        } else ReactionResult.Recorded
    }

    override suspend fun sendMessage(matchId: Long, text: String) = mutex.withLock {
        require(text.isNotBlank()) { "El mensaje no puede estar vacío." }
        check(matches.value.any { it.id == matchId && it.status == MatchStatus.ACTIVE }) {
            "Esta conversación está cerrada."
        }
        messages.value = messages.value + Message(nextMessageId++, matchId, text, fromMe = true)
    }

    override suspend fun sendImage(matchId: Long, imageBase64: String, caption: String) = mutex.withLock {
        check(matches.value.any { it.id == matchId && it.status == MatchStatus.ACTIVE }) { "Esta conversaciÃ³n estÃ¡ cerrada." }
        messages.value = messages.value + Message(nextMessageId++, matchId, caption, fromMe = true)
    }

    override suspend fun closeMatch(matchId: Long) = changeStatus(matchId, MatchStatus.CLOSED)
    override suspend fun blockMatch(matchId: Long) = changeStatus(matchId, MatchStatus.BLOCKED)

    private suspend fun changeStatus(matchId: Long, status: MatchStatus) = mutex.withLock {
        check(matches.value.any { it.id == matchId }) { "El match no existe." }
        matches.value = matches.value.map { if (it.id == matchId) it.copy(status = status) else it }
    }
}
