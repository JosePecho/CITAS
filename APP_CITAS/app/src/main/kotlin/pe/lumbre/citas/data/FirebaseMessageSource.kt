package pe.lumbre.citas.data

import com.google.android.gms.tasks.Task
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.database.*
import kotlinx.coroutines.*
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.*
import org.json.JSONObject
import pe.lumbre.data.remote.ApiClient
import pe.lumbre.data.remote.RealtimeMessageSource
import pe.lumbre.domain.model.Message
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

/** Firebase escucha; enviar sigue pasando por la autorización y la cola durable del servidor. */
class FirebaseMessageSource(private val client: ApiClient) : RealtimeMessageSource {
    override fun observe(matchId: Long, fallback: () -> Flow<List<Message>>): Flow<List<Message>> = flow {
        while (currentCoroutineContext().isActive) {
            val access = withContext(Dispatchers.IO) {
                JSONObject(client.request("POST", "/matches/$matchId/realtime"))
            }
            if (access.getString("mode") == "http") {
                emitAll(fallback())
                return@flow
            }
            require(access.getString("database_url").trimEnd('/') == DATABASE_URL) { "El proyecto del chat no coincide con la aplicación." }
            val auth = FirebaseAuth.getInstance()
            auth.signInWithCustomToken(access.getString("token")).resultAwait()
            val uid = access.getString("uid")
            check(auth.currentUser?.uid == uid) { "No se pudo verificar la sesión del chat." }
            val query = FirebaseDatabase.getInstance(DATABASE_URL)
                .getReference(access.getString("path")).orderByKey().limitToLast(access.getInt("limite"))
            // Cada 90 segundos se renueva la autorización con la sesión del backend.
            withTimeoutOrNull(90_000) { emitAll(listen(query, matchId, uid)) }
        }
    }

    private fun listen(query: Query, matchId: Long, uid: String): Flow<List<Message>> = callbackFlow {
        val listener = object : ValueEventListener {
            override fun onDataChange(snapshot: DataSnapshot) {
                try {
                    val messages = snapshot.children.map { item ->
                        Message(
                            id = requireNotNull(item.child("id").getValue(Long::class.java)),
                            matchId = matchId,
                            text = item.child("contenido").getValue(String::class.java).orEmpty(),
                            fromMe = item.child("remitente_id").getValue(Long::class.java)?.toString() == uid,
                            imagePath = if (item.child("tipo").getValue(String::class.java) == "imagen")
                                "/matches/$matchId/mensajes/${item.child("id").getValue(Long::class.java)}/imagen" else null,
                            reactions = item.child("reacciones").children.mapNotNull { child ->
                                val reaction = pe.lumbre.domain.model.MessageReaction.entries.firstOrNull { it.emoji == child.key }
                                val count = child.getValue(Long::class.java)?.toInt()
                                if (reaction != null && count != null) reaction to count else null
                            }.toMap(),
                            myReaction = pe.lumbre.domain.model.MessageReaction.entries.firstOrNull {
                                it.emoji == item.child("reacciones_por_usuario").child(uid).getValue(String::class.java)
                            },
                        )
                    }.sortedBy { it.id }
                    trySend(messages)
                } catch (error: Exception) { close(error) }
            }
            override fun onCancelled(error: DatabaseError) {
                close(IllegalStateException("No se pudo acceder al chat en tiempo real. Vuelve a abrir la conversación.", error.toException()))
            }
        }
        query.addValueEventListener(listener)
        awaitClose { query.removeEventListener(listener) }
    }

    companion object {
        private const val DATABASE_URL = "https://lumbre-b1003-default-rtdb.firebaseio.com"
    }
}

private suspend fun <T> Task<T>.resultAwait(): T = suspendCancellableCoroutine { continuation ->
    addOnCompleteListener { task ->
        if (continuation.isActive) {
            if (task.isSuccessful) continuation.resume(task.result)
            else continuation.resumeWithException(IllegalStateException("No se pudo iniciar la sesión del chat.", task.exception))
        }
    }
}
