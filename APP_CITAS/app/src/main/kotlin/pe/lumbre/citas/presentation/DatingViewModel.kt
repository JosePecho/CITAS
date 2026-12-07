package pe.lumbre.citas.presentation

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import pe.lumbre.domain.model.*
import pe.lumbre.domain.usecase.*

data class DatingUiState(
    val profiles: List<Profile> = emptyList(),
    val matches: List<Match> = emptyList(),
    val messages: List<Message> = emptyList(),
    val selectedMatchId: Long? = null,
    val loading: Boolean = true,
    val busy: Boolean = false,
    val notice: String? = null,
)

private data class OperationState(val busy: Boolean = false, val notice: String? = null)

@OptIn(ExperimentalCoroutinesApi::class)
class DatingViewModel(
    observeProfiles: ObserveProfiles,
    observeMatches: ObserveMatches,
    observeMessages: ObserveMessages,
    private val reactToProfile: ReactToProfile,
    private val sendMessage: SendMessage,
    private val sendMessageImage: SendMessageImage,
    private val reactToMessageUseCase: ReactToMessage,
    private val closeMatch: CloseMatch,
    private val blockMatch: BlockMatch,
    observeOwnProfile: ObserveOwnProfile,
    private val saveOwnProfile: SaveOwnProfile,
    private val authenticate: Authenticate,
    private val authenticateGoogle: AuthenticateGoogle,
    private val endSession: EndSession,
    private val refreshDating: RefreshDating,
    private val savedState: SavedStateHandle,
) : ViewModel() {
    private val selected = savedState.getStateFlow<Long?>("matchId", null)
    private val operation = MutableStateFlow(OperationState())
    val ownProfile = observeOwnProfile().stateIn(viewModelScope, SharingStarted.Eagerly, OnboardingProfile())
    fun refresh(radius: Int = 10) = perform { refreshDating(radius); null }
    fun google(idToken: String, email: String, onDone: (Boolean) -> Unit) = perform {
        onDone(authenticateGoogle(idToken, email))
        null
    }
    fun endSession(deleteAccount: Boolean, onDone: () -> Unit) = perform {
        endSession.invoke(deleteAccount)
        savedState["matchId"] = null
        onDone()
        null
    }
    fun authenticate(email: String, password: String, register: Boolean, onDone: (Boolean) -> Unit) = perform {
        val completed = authenticate.invoke(email, password, register)
        onDone(completed)
        null
    }
    fun saveProfile(profile: OnboardingProfile, onSaved: () -> Unit) = perform {
        saveOwnProfile(profile)
        onSaved()
        null
    }
    private val chat = selected.flatMapLatest { id ->
        if (id == null) flowOf(id to emptyList<Message>())
        else observeMessages(id).map { id to it }.catch {exception ->
            if(exception is CancellationException) throw exception
            operation.update{it.copy(notice=exception.message ?: "No se pudo cargar el chat.")}
            emit(id to emptyList())
        }
    }
    val state: StateFlow<DatingUiState> = combine(
        observeProfiles(), observeMatches(), chat, operation,
    ) { profiles, matches, chat, operation ->
        DatingUiState(profiles, matches, chat.second, chat.first, false, operation.busy, operation.notice)
    }.catch { exception ->
        if (exception is CancellationException) throw exception
        operation.update { it.copy(notice = exception.message ?: "No se pudieron cargar los datos.") }
        emit(DatingUiState(loading = false, notice = exception.message ?: "No se pudieron cargar los datos."))
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), DatingUiState())

    fun selectChat(id: Long?) { savedState["matchId"] = id }
    fun clearNotice() { operation.update { it.copy(notice = null) } }

    fun react(profileId: Long, reaction: Reaction) = perform {
        when (val result = reactToProfile(profileId, reaction)) {
            is ReactionResult.Matched -> "¡Lumbre encendida con ${result.match.profile.name}! Ya pueden conversar."
            ReactionResult.Recorded -> if (reaction == Reaction.LIKE) "Chispa enviada." else null
        }
    }
    fun send(text: String, onSent: () -> Unit) = perform {
        val id = selected.value ?: error("Selecciona una conversación.")
        sendMessage(id, text)
        onSent()
        null
    }
    fun sendImage(imageBase64: String, caption: String = "Foto", onSent: () -> Unit) = perform {
        val id = selected.value ?: error("Selecciona una conversaciÃ³n.")
        sendMessageImage(id, imageBase64, caption)
        onSent()
        null
    }
    fun reactToMessage(matchId: Long, messageId: Long, reaction: MessageReaction?) = perform {
        reactToMessageUseCase(matchId, messageId, reaction)
        null
    }
    fun close(id: Long) = perform { closeMatch(id); "Match cerrado." }
    fun block(id: Long) = perform { blockMatch(id); savedState["matchId"]=null; "Perfil bloqueado." }

    private fun perform(action: suspend () -> String?) {
        if (operation.value.busy) return
        operation.value = OperationState(busy = true)
        viewModelScope.launch {
            try { operation.value = OperationState(notice = action()) }
            catch (exception: CancellationException) { throw exception }
            catch (exception: Exception) {
                operation.value = OperationState(notice = exception.message ?: "No se pudo completar la acción.")
            } finally { operation.update { it.copy(busy = false) } }
        }
    }
}
