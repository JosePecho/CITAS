import ast
from datetime import date
from pathlib import Path

import pytest

from lumbre.domain.models import InvalidInput, Profile
from lumbre.infrastructure.security import ArgonPasswords


@pytest.mark.parametrize("birth,valid", [(date(2008, 10, 14), True), (date(2008, 10, 15), False), (date(2027, 1, 1), False), (date(1900, 1, 1), False)])
def test_age_boundaries(birth, valid):
    profile = Profile("Ana", "Pérez", birth, "mujer")
    if valid:
        profile.validate(date(2026, 10, 14))
    else:
        with pytest.raises(InvalidInput):
            profile.validate(date(2026, 10, 14))


def test_password_hash():
    passwords = ArgonPasswords()
    encoded = passwords.hash("una-contraseña-segura")
    assert encoded.startswith("$argon2id$")
    assert passwords.verify(encoded, "una-contraseña-segura")
    assert not passwords.verify(encoded, "incorrecta")
    assert not passwords.verify("hash inválido", "incorrecta")


def test_dependency_direction():
    root = Path(__file__).parents[1] / "src" / "lumbre"
    for layer in ("domain", "application"):
        for path in (root / layer).glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                modules = [node.module or ""] if isinstance(node, ast.ImportFrom) else (
                    [entry.name for entry in node.names] if isinstance(node, ast.Import) else []
                )
                for module in modules:
                    assert not module.startswith(("fastapi", "pydantic", "pymysql", "argon2", "lumbre.infrastructure", "lumbre.presentation")), path
                    if layer == "domain":
                        assert not module.startswith("lumbre.application"), path
