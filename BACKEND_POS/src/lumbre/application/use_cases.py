import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from lumbre.application.ports import Passwords, Repository
from lumbre.domain.models import InvalidInput, NotFound, Profile, Unauthorized


def token_digest(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


class Accounts:
    def __init__(self, repository: Repository, passwords: Passwords, session_hours: int = 24, google_identity=None):
        self.repository = repository
        self.passwords = passwords
        self.session_hours = session_hours
        self.google_identity = google_identity
        # Igualar el trabajo de verificación cuando el correo no existe.
        self.dummy_hash = passwords.hash(secrets.token_urlsafe(32))

    def register(self, email: str, password: str) -> dict:
        if not 12 <= len(password) <= 128:
            raise InvalidInput("La contraseña debe tener entre 12 y 128 caracteres")
        account = self.repository.create_account(email.strip().lower(), self.passwords.hash(password))
        return {"usuario_id": account.id}

    def login(self, email: str, password: str) -> dict:
        account = self.repository.find_account(email.strip().lower())
        valid = self.passwords.verify(account.password_hash if account else self.dummy_hash, password)
        if not account or not valid:
            raise Unauthorized("Credenciales inválidas")
        return self._session(account.id)

    def google(self, firebase_token: str) -> dict:
        if self.google_identity is None:
            from lumbre.domain.models import ServiceUnavailable
            raise ServiceUnavailable('Google todavía no está configurado en el servidor.')
        uid, email = self.google_identity.verify(firebase_token)
        user_id = self.repository.google_account(uid, email)
        return self._session(user_id)

    def _session(self, user_id: int) -> dict:
        token = secrets.token_urlsafe(48)
        expires = datetime.now(timezone.utc) + timedelta(hours=self.session_hours)
        self.repository.save_session(user_id, token_digest(token), expires)
        return {"access_token": token, "token_type": "bearer", "expira_en": expires}

    def authenticate(self, token: str) -> int:
        user_id = self.repository.session_user(token_digest(token))
        if user_id is None:
            raise Unauthorized("Sesión inválida o vencida")
        return user_id

    def logout(self, token: str) -> None:
        self.repository.revoke_session(token_digest(token))

    def delete(self, user_id: int) -> None:
        self.repository.delete_account(user_id)


class Profiles:
    def __init__(self, repository: Repository):
        self.repository = repository

    def interests(self) -> list[dict]:
        return self.repository.interests()

    def update(self, user_id: int, profile: Profile) -> dict:
        profile.validate(datetime.now(timezone.utc).date())
        self.repository.save_profile(user_id, profile)
        return self.get(user_id)

    def get(self, user_id: int) -> dict:
        profile = self.repository.get_profile(user_id)
        if profile is None:
            raise NotFound("Perfil pendiente de completar")
        return profile
