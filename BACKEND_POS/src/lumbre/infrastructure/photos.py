"""Private photo storage: clients never choose file paths or moderation state."""
import base64
import binascii
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError

from lumbre.domain.models import InvalidInput, NotFound


class Photos:
    def __init__(self, repository, directory: Path, approve_local=False):
        self.repository = repository
        self.directory = directory
        self.approve_local = approve_local

    def replace(self, user_id, photos):
        prepared = []
        created = []
        try:
            for item in photos:
                if item.startswith('/fotos/'):
                    prepared.append((item.removeprefix('/fotos/'), None))
                    continue
                try:
                    raw = base64.b64decode(item, validate=True)
                    if len(raw) > 2_000_000:
                        raise InvalidInput('Cada foto debe ocupar menos de 2 MB')
                    with Image.open(BytesIO(raw)) as image:
                        if image.width * image.height > 20_000_000:
                            raise InvalidInput('La imagen es demasiado grande')
                        image = ImageOps.exif_transpose(image).convert('RGB')
                        image.thumbnail((1280, 1280))
                        output = BytesIO()
                        image.save(output, 'JPEG', quality=85)
                except (ValueError, binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
                    raise InvalidInput('Selecciona una imagen válida') from exc
                key = uuid4().hex + '.jpg'
                self.directory.mkdir(parents=True, exist_ok=True)
                path = self.directory / key
                path.write_bytes(output.getvalue())
                created.append(path)
                prepared.append((key, 'aprobada' if self.approve_local else 'pendiente'))
            self.repository.replace_photos(user_id, prepared)
        except Exception:
            for path in created:
                path.unlink(missing_ok=True)
            raise
        return {'fotos': ['/fotos/' + key for key, _ in prepared]}

    def read(self, viewer, key):
        if not self.repository.can_read_photo(viewer, key):
            raise NotFound('Foto no disponible')
        # Only generated UUID names are accepted, even if a legacy DB row exists.
        if len(key) != 36 or not key.endswith('.jpg') or any(c not in '0123456789abcdef' for c in key[:-4]):
            raise NotFound('Foto no disponible')
        path = self.directory / key
        if not path.is_file():
            raise NotFound('Foto no disponible')
        return path.read_bytes()


class ChatImages:
    """Private message-image storage. The message row controls who may read it."""
    def __init__(self, repository, directory: Path):
        self.repository = repository
        self.directory = directory

    def send(self, user_id, match_id, encoded, caption="Foto"):
        try:
            raw = base64.b64decode(encoded, validate=True)
            if len(raw) > 2_000_000:
                raise InvalidInput('La foto debe ocupar menos de 2 MB')
            with Image.open(BytesIO(raw)) as image:
                if image.width * image.height > 20_000_000:
                    raise InvalidInput('La imagen es demasiado grande')
                image = ImageOps.exif_transpose(image).convert('RGB')
                image.thumbnail((1280, 1280))
                output = BytesIO()
                image.save(output, 'JPEG', quality=85)
        except (ValueError, binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
            raise InvalidInput('Selecciona una imagen válida') from exc

        key = uuid4().hex + '.jpg'
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / key
        path.write_bytes(output.getvalue())
        try:
            return self.repository.send_image(user_id, match_id, caption.strip() or 'Foto', key)
        except Exception:
            path.unlink(missing_ok=True)
            raise

    def read(self, user_id, match_id, message_id):
        key = self.repository.message_image_key(user_id, match_id, message_id)
        if len(key) != 36 or not key.endswith('.jpg') or any(c not in '0123456789abcdef' for c in key[:-4]):
            raise NotFound('Foto no disponible')
        path = self.directory / key
        if not path.is_file():
            raise NotFound('Foto no disponible')
        return path.read_bytes()
