"""Composition root: aquí se conectan puertos, adaptadores y HTTP."""
import os
from pathlib import Path

from lumbre.application.use_cases import Accounts, Profiles
from lumbre.application.dating import Dating
from lumbre.infrastructure.mariadb import DatabaseConfig, MariaRepository
from lumbre.infrastructure.security import ArgonPasswords
from lumbre.presentation.http import create_app


def build_app():
    hours = int(os.getenv("LUMBRE_SESSION_HOURS", "24"))
    if not 1 <= hours <= 720:
        raise ValueError("LUMBRE_SESSION_HOURS debe estar entre 1 y 720")
    repository = MariaRepository(DatabaseConfig.from_environment())
    realtime = None
    credential_path = Path(os.getenv('LUMBRE_FIREBASE_CREDENTIALS', str(Path(__file__).resolve().parents[2] / '.secrets/firebase-admin.json')))
    enabled = os.getenv('LUMBRE_FIREBASE_ENABLED', '0')
    if enabled == '1' or (enabled == 'auto' and credential_path.is_file()):
        import firebase_admin
        from firebase_admin import credentials
        from lumbre.infrastructure.firebase_chat import FirebaseChat
        database_url = os.getenv('LUMBRE_FIREBASE_DATABASE_URL', 'https://lumbre-b1003-default-rtdb.firebaseio.com')
        app = firebase_admin.initialize_app(credentials.Certificate(str(credential_path)), {
            'databaseURL': database_url, 'httpTimeout': 5,
        }, name='lumbre-chat')
        repository.firebase_enabled = True
        realtime = FirebaseChat(repository, app, database_url)
    from lumbre.infrastructure.photos import ChatImages, Photos
    media_dir = Path(os.getenv('LUMBRE_MEDIA_DIR', str(Path(__file__).resolve().parents[2] / '.media')))
    photos = Photos(repository, media_dir,
                    approve_local=os.getenv('LUMBRE_LOCAL_PHOTO_APPROVAL') == '1')
    chat_images = ChatImages(repository, media_dir)
    from lumbre.infrastructure.firebase_identity import FirebaseGoogleIdentity
    google_identity = FirebaseGoogleIdentity(os.getenv('LUMBRE_FIREBASE_PROJECT_ID', 'lumbre-b1003'))
    app = create_app(Accounts(repository, ArgonPasswords(), hours, google_identity), Profiles(repository), Dating(repository), realtime, photos, chat_images)
    return app
