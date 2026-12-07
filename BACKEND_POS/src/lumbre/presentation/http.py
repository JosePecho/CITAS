from datetime import date
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field

from lumbre.application.use_cases import Accounts, Profiles
from lumbre.application.dating import Dating
from lumbre.domain.models import Conflict, InvalidInput, NotFound, Profile, Unauthorized, ServiceUnavailable


class Credentials(BaseModel):
    correo: EmailStr = Field(max_length=255)
    contrasena: str = Field(min_length=1, max_length=128)


class ProfileInput(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    apellido: str = Field(min_length=1, max_length=100)
    fecha_nacimiento: date
    identidad_genero: Literal["mujer", "hombre", "no_binario", "prefiero_no_decir"]
    ciudad: str | None = Field(default=None, max_length=100)
    vibra_biografia: str | None = Field(default=None, max_length=250)
    intereses: list[int] = Field(default_factory=list, max_length=50)
    preferencia_genero: Literal["mujer", "hombre", "ambos", "no_binario", "todos"] = "todos"
    edad_minima: int = Field(default=18, ge=18, le=120)
    edad_maxima: int = Field(default=70, ge=18, le=120)
    cuenta_completada: bool = False


class GoogleCredentials(BaseModel):
    id_token: str = Field(min_length=1, max_length=16000)


class ReactionInput(BaseModel):
    tipo_accion: Literal["like", "dislike"]


class MessageInput(BaseModel):
    contenido: str = Field(min_length=1, max_length=2000)


class MessageImageInput(BaseModel):
    imagen: str = Field(min_length=1, max_length=2_700_000)
    contenido: str = Field(default='Foto', max_length=2000)


class MessageReactionInput(BaseModel):
    reaccion: Literal['❤️', '🙂', '😠', '😢'] | None


class PhotosInput(BaseModel):
    fotos: list[Annotated[str, Field(max_length=2_700_000)]] = Field(max_length=6)


def create_app(accounts: Accounts, profiles: Profiles, dating: Dating | None = None, realtime=None, photos=None, chat_images=None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        if realtime is not None:
            realtime.start()
        try:
            yield
        finally:
            if realtime is not None:
                realtime.stop()
    app = FastAPI(title="Lumbre API", version="0.1.0", lifespan=lifespan)
    dating = dating or Dating(profiles.repository)
    bearer = HTTPBearer(auto_error=False)

    for error, status in [(InvalidInput, 422), (Unauthorized, 401), (Conflict, 409), (NotFound, 404), (ServiceUnavailable, 503)]:
        def handler(request: Request, exc: Exception, status_code=status):
            headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
            return JSONResponse({"detail": str(exc)}, status_code=status_code, headers=headers)
        app.add_exception_handler(error, handler)

    def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
        if credentials is None:
            raise Unauthorized("Se requiere una sesión")
        return credentials.credentials

    def actor(secret: Annotated[str, Depends(token)]) -> int:
        return accounts.authenticate(secret)

    @app.get("/health", tags=["operación"])
    def health():
        return {"status": "ok"}

    @app.post("/api/v1/auth/registro", status_code=201, tags=["autenticación"])
    def register(body: Credentials):
        return accounts.register(str(body.correo), body.contrasena)

    @app.post("/api/v1/auth/login", tags=["autenticación"])
    def login(body: Credentials, response: Response):
        response.headers["Cache-Control"] = "no-store"
        return accounts.login(str(body.correo), body.contrasena)

    @app.post("/api/v1/auth/logout", status_code=204, tags=["autenticación"])
    def logout(secret: Annotated[str, Depends(token)], user_id: Annotated[int, Depends(actor)]):
        accounts.logout(secret)
        return Response(status_code=204)

    @app.post('/api/v1/auth/google', tags=['autenticación'], description='Intercambia un ID token Firebase de Google por una sesión Lumbre. Vincula el correo verificado con su cuenta directa activa, sin contraseña adicional.')
    def google_login(body: GoogleCredentials, response: Response):
        response.headers['Cache-Control'] = 'no-store'
        return accounts.google(body.id_token)

    @app.get("/api/v1/perfil", tags=["perfil"])
    def get_profile(user_id: Annotated[int, Depends(actor)]):
        return profiles.get(user_id)

    @app.delete('/api/v1/cuenta', status_code=204, tags=['autenticación'], description='Elimina lógicamente la cuenta autenticada y revoca todas sus sesiones.')
    def delete_account(user_id: Annotated[int, Depends(actor)]):
        accounts.delete(user_id)
        return Response(status_code=204)

    @app.put("/api/v1/perfil", tags=["perfil"])
    def update_profile(body: ProfileInput, user_id: Annotated[int, Depends(actor)]):
        return profiles.update(user_id, Profile(
            body.nombre, body.apellido, body.fecha_nacimiento, body.identidad_genero,
            body.ciudad, body.vibra_biografia,
            tuple(body.intereses), body.preferencia_genero, body.edad_minima,
            body.edad_maxima, body.cuenta_completada,
        ))

    @app.get("/api/v1/intereses", tags=["catálogos"])
    def interests():
        return profiles.interests()

    @app.put('/api/v1/perfil/fotos', tags=['perfil'])
    def replace_photos(body: PhotosInput, user_id: Annotated[int, Depends(actor)]):
        if photos is None:
            raise ServiceUnavailable('Fotos no disponibles')
        return photos.replace(user_id, body.fotos)

    @app.get('/api/v1/fotos/{key}', tags=['perfil'])
    def read_photo(key: str, user_id: Annotated[int, Depends(actor)]):
        if photos is None:
            raise NotFound('Foto no disponible')
        return Response(photos.read(user_id, key), media_type='image/jpeg', headers={'Cache-Control': 'private, no-store'})

    @app.get("/api/v1/descubrir", tags=["descubrimiento"], description="Descubre perfiles adultos completos y activos sin filtrar por preferencias de edad, género o distancia. Excluye la propia cuenta, bloqueos y perfiles ya reaccionados.")
    def discover(user_id: Annotated[int, Depends(actor)], radio_km: int = Query(10, ge=1, le=500, deprecated=True, description="Compatibilidad con clientes anteriores; no limita los resultados."),
                 despues: int = Query(0, ge=0), limite: int = Query(30, ge=1, le=100)):
        return dating.discover(user_id, radio_km, despues, limite)

    @app.post("/api/v1/perfiles/{target_id}/reaccion", tags=["descubrimiento"])
    def react(target_id: int, body: ReactionInput, user_id: Annotated[int, Depends(actor)]):
        return dating.react(user_id, target_id, body.tipo_accion)

    @app.get("/api/v1/matches", tags=["matches"])
    def matches(user_id: Annotated[int, Depends(actor)]):
        return dating.matches(user_id)

    @app.get("/api/v1/matches/{match_id}/mensajes", tags=["chat"])
    def messages(match_id: int, user_id: Annotated[int, Depends(actor)], despues: int = Query(0, ge=0), limite: int = Query(50, ge=1, le=100)):
        return dating.messages(user_id, match_id, despues, limite)

    @app.post("/api/v1/matches/{match_id}/realtime", tags=["chat"], description="Autoriza al participante del match y emite un token Firebase. La ruta RTDB es de solo lectura para los dos participantes. Nunca devuelve claves de servidor.")
    def connect_realtime(match_id: int, user_id: Annotated[int, Depends(actor)], response: Response):
        response.headers['Cache-Control'] = 'no-store'
        if realtime is None:
            dating.messages(user_id, match_id, 0, 1)
            return {'mode': 'http'}
        return realtime.connect(user_id, match_id)

    @app.post("/api/v1/matches/{match_id}/mensajes", status_code=201, tags=["chat"])
    def send(match_id: int, body: MessageInput, user_id: Annotated[int, Depends(actor)]):
        return dating.send(user_id, match_id, body.contenido)

    @app.post('/api/v1/matches/{match_id}/imagenes', status_code=201, tags=['chat'], description='Envía una foto JPEG/PNG al match. Se normaliza a JPEG y solo los participantes autorizados pueden leerla.')
    def send_chat_image(match_id: int, body: MessageImageInput, user_id: Annotated[int, Depends(actor)]):
        if chat_images is None:
            raise ServiceUnavailable('El envío de fotos por chat no está disponible.')
        return chat_images.send(user_id, match_id, body.imagen, body.contenido)

    @app.get('/api/v1/matches/{match_id}/mensajes/{message_id}/imagen', tags=['chat'])
    def read_chat_image(match_id: int, message_id: int, user_id: Annotated[int, Depends(actor)]):
        if chat_images is None:
            raise NotFound('Foto no disponible')
        return Response(chat_images.read(user_id, match_id, message_id), media_type='image/jpeg',
                        headers={'Cache-Control': 'private, no-store'})

    @app.put('/api/v1/matches/{match_id}/mensajes/{message_id}/reaccion', tags=['chat'], description='Agrega, cambia o quita la reacción autenticada del usuario al mensaje.')
    def react_to_message(match_id: int, message_id: int, body: MessageReactionInput, user_id: Annotated[int, Depends(actor)]):
        return dating.react_to_message(user_id, match_id, message_id, body.reaccion)

    @app.post("/api/v1/matches/{match_id}/cerrar", status_code=204, tags=["matches"])
    def close(match_id: int, user_id: Annotated[int, Depends(actor)]):
        dating.close(user_id, match_id)
        return Response(status_code=204)

    @app.post("/api/v1/matches/{match_id}/bloquear", status_code=204, tags=["matches"])
    def block(match_id: int, user_id: Annotated[int, Depends(actor)]):
        dating.close(user_id, match_id, block=True)
        return Response(status_code=204)

    return app
