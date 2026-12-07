"""Validate Firebase signatures and project boundaries without accepting client claims."""
from google.auth import exceptions
from google.auth.transport.requests import Request
from google.oauth2 import id_token
from email_validator import validate_email, EmailNotValidError

from lumbre.domain.models import Unauthorized, ServiceUnavailable

CERTIFICATES = 'https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com'


class FirebaseGoogleIdentity:
    def __init__(self, project_id, certificates_url=CERTIFICATES):
        self.project_id = project_id
        self.certificates_url = certificates_url

    def verify(self, token):
        class BoundedRequest(Request):
            def __call__(self, *args, **kwargs):
                kwargs['timeout'] = 8
                return super().__call__(*args, **kwargs)
        try:
            claims = id_token.verify_token(token, BoundedRequest(), audience=self.project_id,
                                           certs_url=self.certificates_url, clock_skew_in_seconds=30)
        except exceptions.TransportError as exc:
            raise ServiceUnavailable('No se pudo verificar Google. Inténtalo nuevamente.') from exc
        except (ValueError, exceptions.GoogleAuthError) as exc:
            raise Unauthorized('La sesión de Google no es válida. Vuelve a iniciar sesión.') from exc
        uid = claims.get('sub')
        if (claims.get('iss') != 'https://securetoken.google.com/' + self.project_id
                or not isinstance(uid, str) or not 1 <= len(uid) <= 128
                or claims.get('email_verified') is not True
                or claims.get('firebase', {}).get('sign_in_provider') != 'google.com'):
            raise Unauthorized('Se requiere una cuenta de Google verificada de este proyecto.')
        try:
            email = validate_email(claims.get('email', ''), check_deliverability=False).normalized.lower()
        except EmailNotValidError as exc:
            raise Unauthorized('Google no proporcionó un correo verificado.') from exc
        return uid, email
