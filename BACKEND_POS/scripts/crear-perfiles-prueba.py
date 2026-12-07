"""Crea cuentas ficticias compatibles sin modificar perfiles ni reacciones existentes."""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import os
import secrets

from lumbre.domain.models import Profile
from lumbre.infrastructure.mariadb import DatabaseConfig, MariaRepository
from lumbre.infrastructure.security import ArgonPasswords

parser = argparse.ArgumentParser()
parser.add_argument("--usuario", required=True, type=int)
parser.add_argument("--cantidad", default=5, type=int, choices=range(1, 51))
parser.add_argument("--inicio", default=0, type=int)
args = parser.parse_args()
if args.inicio < 0:
    parser.error("--inicio debe ser positivo o cero")
root = Path(__file__).resolve().parents[1]
for line in (root / ".env").read_text(encoding="utf-8").splitlines():
    if line and not line.startswith("#"):
        key, value = line.split("=", 1)
        os.environ.setdefault(key, value)

repository = MariaRepository(DatabaseConfig.from_environment())
today = datetime.now(timezone.utc).date()
passwords = ArgonPasswords()
# Credenciales aleatorias no expuestas ni conservadas; no son cuentas de personas.
hashes = [passwords.hash(secrets.token_urlsafe(48)) for _ in range(args.cantidad)]
created = []
with repository.transaction() as cursor:
    cursor.execute("SELECT id FROM usuarios WHERE id=%s AND estado='activo' AND eliminado_en IS NULL FOR UPDATE", (args.usuario,))
    if not cursor.fetchone():
        raise SystemExit("No existe una cuenta activa con ese ID")
    cursor.execute(
        "SELECT p.ciudad,p.latitud,p.longitud,b.* FROM perfiles_actuales p "
        "JOIN preferencias_busqueda b ON b.usuario_id=p.usuario_id WHERE p.usuario_id=%s", (args.usuario,),
    )
    own = cursor.fetchone()
    if not own:
        raise SystemExit("Completar perfil y preferencias antes de crear ejemplos")
    cursor.execute("SELECT interes_id FROM usuario_intereses WHERE usuario_id=%s ORDER BY interes_id", (args.usuario,))
    interests = [item["interes_id"] for item in cursor.fetchall()]
    if len(interests) < 2:
        cursor.execute("SELECT id FROM intereses ORDER BY id LIMIT 3")
        interests = [item["id"] for item in cursor.fetchall()]
    genders = {"mujer": ["mujer"], "hombre": ["hombre"], "no_binario": ["no_binario"],
               "ambos": ["mujer", "hombre"], "todos": ["mujer", "hombre", "no_binario"]}[own["preferencia_genero"]]
    names = {"mujer": ["Valentina", "Camila", "Sofía", "Lucía", "Mariana", "Andrea", "Daniela", "Paula", "Renata", "Isabella", "Natalia", "Jimena", "Carolina", "Fernanda", "Alessandra", "Gabriela", "Victoria", "Antonella", "Elena", "Claudia", "Adriana", "Valeria", "Micaela", "Alejandra"],
             "hombre": ["Mateo", "Diego", "Andrés", "Bruno", "Gabriel", "Sebastián", "Nicolás", "Joaquín", "Leonardo", "Adrián", "Santiago", "Rodrigo", "Daniel", "Lucas", "Martín", "Rafael", "Eduardo", "Alonso", "Emilio", "Tomás", "Álvaro", "Franco", "Samuel", "David"],
             "no_binario": ["Alex", "Ari", "Dani", "Sam", "Noa", "Andy", "Cris", "Fran", "Ren", "Sol", "Paz", "Sasha"]}
    descriptions = ["Me gusta el cine y descubrir nuevos libros.", "Disfruto de la música y las buenas conversaciones.",
                    "Cocinar, compartir un café y salir a pasear.", "Me gustan los viajes y pasar tiempo con mis mascotas.",
                    "Una buena película y una tarde tranquila."]
    for offset in range(args.cantidad):
        index = args.inicio + offset
        email = f"demo.descubrir.{args.usuario}.{index+1}@example.invalid"
        cursor.execute("SELECT id FROM usuarios WHERE correo_electronico=%s", (email,))
        existing = cursor.fetchone()
        if existing:
            created.append(existing["id"])
            continue
        gender = genders[index % len(genders)]
        name = names[gender][index % len(names[gender])]
        age = own["edad_minima"] + round((own["edad_maxima"]-own["edad_minima"])*offset/max(1, args.cantidad-1))
        try:
            birth = today.replace(year=today.year-age)
        except ValueError:
            birth = today.replace(year=today.year-age, day=28)
        profile = Profile(name, "Demo", birth, gender, own["ciudad"], "Perfil de prueba. " + descriptions[index % len(descriptions)],
                          tuple(interests), "todos", 18, 120, True)
        profile.validate(today)
        cursor.execute("INSERT INTO usuarios(correo_electronico,cuenta_completada,paso_onboarding) VALUES(%s,1,6)", (email,))
        user_id = cursor.lastrowid
        cursor.execute("INSERT INTO identidades_auth(usuario_id,proveedor,identificador,contrasena_hash) VALUES(%s,'directo',%s,%s)",
                       (user_id, f"usuario:{user_id}", hashes[offset]))
        # Si hay ubicación, usar un punto sintético cercano para estos ejemplos.
        latitude, longitude = own["latitud"], own["longitud"]
        if latitude is not None and longitude is not None:
            latitude = max(-90, min(90, float(latitude)+0.0001*(index+1)))
        cursor.execute(
            "INSERT INTO perfiles(usuario_id,nombre,apellido,fecha_nacimiento,identidad_genero,ciudad,vibra_biografia,latitud,longitud,porcentaje_completado) "
            "VALUES(%s,%s,'Demo',%s,%s,%s,%s,%s,%s,83)",
            (user_id, name, birth, gender, profile.city, profile.biography, latitude, longitude),
        )
        cursor.execute("INSERT INTO preferencias_busqueda(usuario_id,preferencia_genero,edad_minima,edad_maxima) VALUES(%s,'todos',18,120)", (user_id,))
        for interest_id in interests:
            cursor.execute("INSERT INTO usuario_intereses(usuario_id,interes_id) VALUES(%s,%s)", (user_id, interest_id))
        created.append(user_id)

page = repository.discover(args.usuario, own["radio_busqueda_km"], 0, 100)
visible = [profile for profile in page["perfiles"] if profile["id"] in created]
print(f"{args.cantidad} perfiles de prueba preparados; {len(visible)} visibles en Descubrir")
for profile in visible:
    print(f"{profile['nombre']}: {profile['edad']} años (ID {profile['id']})")
if len(visible) != args.cantidad:
    print("Los perfiles existentes ya reaccionados o bloqueados no se vuelven a mostrar.")
