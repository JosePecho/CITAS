package pe.lumbre.domain.model

data class Profile(
    val id: Long,
    val name: String,
    val age: Int,
    val city: String,
    val biography: String,
    val interests: List<String>,
    val distanceKm: Int? = null,
    val photos: List<String> = emptyList(),
)

enum class Reaction { LIKE, DISLIKE }
enum class MatchStatus { ACTIVE, CLOSED, BLOCKED }
data class Match(val id: Long, val profile: Profile, val status: MatchStatus = MatchStatus.ACTIVE)
enum class MessageReaction(val emoji: String) { HEART("❤️"), HAPPY("🙂"), ANGRY("😠"), SAD("😢") }
data class Message(val id: Long, val matchId: Long, val text: String, val fromMe: Boolean, val imagePath: String? = null, val reactions: Map<MessageReaction, Int> = emptyMap(), val myReaction: MessageReaction? = null)

sealed interface ReactionResult {
    data object Recorded : ReactionResult
    data class Matched(val match: Match) : ReactionResult
}
