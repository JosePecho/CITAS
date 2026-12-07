package pe.lumbre.data.remote

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.withContext
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import org.json.JSONArray
import org.json.JSONObject
import pe.lumbre.domain.model.*
import pe.lumbre.domain.repository.DatingRepository

class ApiDatingRepository(private val client: ApiClient, private val realtime: RealtimeMessageSource? = null) : DatingRepository {
    private val profiles = MutableStateFlow<List<Profile>>(emptyList())
    private val matches = MutableStateFlow<List<Match>>(emptyList())
    private val mutex = Mutex()
    private var radius = 10
    suspend fun clearSession() = mutex.withLock {
        profiles.value = emptyList()
        matches.value = emptyList()
    }
    override fun observeProfiles(): Flow<List<Profile>> = profiles.asStateFlow()
    override fun observeMatches(): Flow<List<Match>> = matches.asStateFlow()

    override suspend fun refresh(radius: Int) = withContext(Dispatchers.IO) {
        mutex.withLock {
            this@ApiDatingRepository.radius = radius
            val found = mutableListOf<Profile>()
            var after = 0L
            do {
                val page = JSONObject(client.request("GET", "/descubrir?radio_km=$radius&limite=100&despues=$after"))
                found += array(page.getJSONArray("perfiles"), ::profile)
                after = if (page.isNull("siguiente")) 0 else page.getLong("siguiente")
            } while (after > 0 && found.size < 500)
            val connections = array(JSONArray(client.request("GET", "/matches")), ::match)
            profiles.value = found
            matches.value = connections
        }
    }

    override fun observeMessages(matchId: Long): Flow<List<Message>> =
        realtime?.observe(matchId) { observeHttpMessages(matchId) } ?: observeHttpMessages(matchId)

    private fun observeHttpMessages(matchId: Long): Flow<List<Message>> = flow {
        while (true) {
            val history = mutableListOf<Message>()
            var after = 0L
            do {
                val page = JSONArray(client.request("GET", "/matches/$matchId/mensajes?despues=$after&limite=100"))
                val items = array(page) { item ->
                    val reactionJson = runCatching {
                        item.optJSONObject("reacciones") ?: item.optString("reacciones").takeIf { it.startsWith("{") }?.let(::JSONObject)
                    }.getOrNull()
                    val reactionCounts = MessageReaction.entries.mapNotNull { reaction ->
                        val count = reactionJson?.optInt(reaction.emoji) ?: 0
                        if (count > 0) reaction to count else null
                    }.toMap()
                    Message(item.getLong("id"), matchId, if (item.isNull("eliminado_en")) item.getString("contenido") else "Mensaje eliminado", item.optInt("propio", 0) == 1,
                        item.optString("imagen").takeIf { it.isNotBlank() && it != "null" }, reactionCounts,
                        MessageReaction.entries.firstOrNull { it.emoji == item.optString("mi_reaccion") })
                }
                history += items
                after = if (page.length() == 100) items.last().id else 0
            } while (after > 0)
            emit(history)
            delay(3_000)
        }
    }.flowOn(Dispatchers.IO)

    override suspend fun react(profileId: Long, reaction: Reaction): ReactionResult = withContext(Dispatchers.IO) {
        mutex.withLock {
        val response = JSONObject(client.request("POST", "/perfiles/$profileId/reaccion", JSONObject().put("tipo_accion", if (reaction == Reaction.LIKE) "like" else "dislike")))
        profiles.value = profiles.value.filterNot { it.id == profileId }
        if (response.isNull("match")) ReactionResult.Recorded
        else {
            val connection = match(response.getJSONObject("match"))
            matches.value = matches.value.filterNot { it.id == connection.id } + connection
            ReactionResult.Matched(connection)
        }
        }
    }

    override suspend fun sendMessage(matchId: Long, text: String) = withContext(Dispatchers.IO) {
        client.request("POST", "/matches/$matchId/mensajes", JSONObject().put("contenido", text))
        Unit
    }

    override suspend fun sendImage(matchId: Long, imageBase64: String, caption: String) = withContext(Dispatchers.IO) {
        client.request("POST", "/matches/$matchId/imagenes", JSONObject().put("imagen", imageBase64).put("contenido", caption))
        Unit
    }

    override suspend fun reactToMessage(matchId: Long, messageId: Long, reaction: MessageReaction?) = withContext(Dispatchers.IO) {
        client.request("PUT", "/matches/$matchId/mensajes/$messageId/reaccion", JSONObject().put("reaccion", reaction?.emoji ?: JSONObject.NULL))
        Unit
    }

    override suspend fun closeMatch(matchId: Long) = change(matchId, "cerrar")
    override suspend fun blockMatch(matchId: Long) = change(matchId, "bloquear")
    private suspend fun change(id: Long, action: String) = withContext(Dispatchers.IO) {
        client.request("POST", "/matches/$id/$action")
        refresh(radius)
    }

    private fun profile(value: JSONObject) = Profile(
        id = value.getLong("id"), name = value.getString("nombre"), age = value.getInt("edad"),
        city = if (value.isNull("ciudad")) "Sin ciudad registrada" else value.getString("ciudad"),
        biography = if (value.isNull("biografia")) "" else value.getString("biografia"),
        interests = value.getJSONArray("intereses").let { items -> (0 until items.length()).map { items.getString(it) } },
        distanceKm = if (value.isNull("distancia_km")) null else kotlin.math.ceil(value.getDouble("distancia_km")).toInt(),
        photos = value.optJSONArray("fotos")?.let { items -> (0 until items.length()).map { items.getString(it) } } ?: emptyList(),
    )
    private fun match(value: JSONObject) = Match(value.getLong("id"), profile(value.getJSONObject("perfil")),
        when (value.getString("estado")) { "activo" -> MatchStatus.ACTIVE; "bloqueado" -> MatchStatus.BLOCKED; else -> MatchStatus.CLOSED })
    private fun <T> array(value: JSONArray, mapper: (JSONObject) -> T): List<T> = (0 until value.length()).map { mapper(value.getJSONObject(it)) }
}
