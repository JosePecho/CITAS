from lumbre.application.ports import Repository
from lumbre.domain.models import InvalidInput


class Dating:
    def __init__(self, repository: Repository):
        self.repository = repository

    def discover(self, actor: int, radius: int = 10, after: int = 0, limit: int = 30) -> dict:
        if not 1 <= radius <= 500 or after < 0 or not 1 <= limit <= 100:
            raise InvalidInput("Filtros de descubrimiento inválidos")
        return self.repository.discover(actor, radius, after, limit)

    def react(self, actor: int, target: int, action: str) -> dict:
        if actor == target or target <= 0 or action not in {"like", "dislike"}:
            raise InvalidInput("Interacción inválida")
        return self.repository.react(actor, target, action)

    def matches(self, actor: int) -> list[dict]:
        return self.repository.list_matches(actor)

    def messages(self, actor: int, match_id: int, after: int = 0, limit: int = 50) -> list[dict]:
        if after < 0 or not 1 <= limit <= 100:
            raise InvalidInput("Paginación inválida")
        return self.repository.messages(actor, match_id, after, limit)

    def send(self, actor: int, match_id: int, content: str) -> dict:
        content = content.strip()
        if not content or len(content) > 2000:
            raise InvalidInput("El mensaje debe tener entre 1 y 2000 caracteres")
        return self.repository.send_message(actor, match_id, content)

    def send_image(self, actor: int, match_id: int, content: str, key: str) -> dict:
        content = content.strip() or 'Foto'
        if len(content) > 2000:
            raise InvalidInput("El texto de la foto no puede superar los 2000 caracteres")
        return self.repository.send_image(actor, match_id, content, key)

    def react_to_message(self, actor: int, match_id: int, message_id: int, reaction: str | None) -> dict:
        if message_id <= 0 or reaction not in {None, '❤️', '🙂', '😠', '😢'}:
            raise InvalidInput('Reacción no válida')
        return self.repository.react_to_message(actor, match_id, message_id, reaction)

    def close(self, actor: int, match_id: int, block: bool = False) -> None:
        self.repository.close_match(actor, match_id, block)
