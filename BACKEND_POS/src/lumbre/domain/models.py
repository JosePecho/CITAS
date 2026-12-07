from dataclasses import dataclass
from datetime import date


class InvalidInput(Exception):
    pass


class Unauthorized(Exception):
    pass


class Conflict(Exception):
    pass


class NotFound(Exception):
    pass


class ServiceUnavailable(Exception):
    pass


@dataclass(frozen=True)
class Account:
    id: int
    email: str
    password_hash: str


@dataclass(frozen=True)
class Profile:
    name: str
    surname: str
    birth_date: date
    gender: str
    city: str | None = None
    biography: str | None = None
    interest_ids: tuple[int, ...] = ()
    preference: str = "todos"
    minimum_age: int = 18
    maximum_age: int = 70
    completed: bool = False

    def validate(self, today: date) -> None:
        age = today.year - self.birth_date.year - (
            (today.month, today.day) < (self.birth_date.month, self.birth_date.day)
        )
        if not 18 <= age <= 120:
            raise InvalidInput("La edad debe estar entre 18 y 120 años")
        if not self.name.strip() or not self.surname.strip():
            raise InvalidInput("Nombre y apellido son obligatorios")
        if len(self.name) > 100 or len(self.surname) > 100:
            raise InvalidInput("Nombre y apellido admiten hasta 100 caracteres")
        if self.gender not in {"mujer", "hombre", "no_binario", "prefiero_no_decir"}:
            raise InvalidInput("Identidad de género inválida")
        if self.city is not None and len(self.city) > 100:
            raise InvalidInput("Ciudad admite hasta 100 caracteres")
        if self.biography is not None and len(self.biography) > 250:
            raise InvalidInput("Biografía admite hasta 250 caracteres")
        if self.preference not in {"mujer", "hombre", "ambos", "no_binario", "todos"}:
            raise InvalidInput("Preferencia inválida")
        if not 18 <= self.minimum_age <= self.maximum_age <= 120:
            raise InvalidInput("Rango de búsqueda inválido")
        if len(set(self.interest_ids)) != len(self.interest_ids) or any(i <= 0 for i in self.interest_ids):
            raise InvalidInput("Intereses inválidos")
        if self.completed and len(self.interest_ids) < 2:
            raise InvalidInput("Selecciona al menos dos intereses")
