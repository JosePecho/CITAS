from lumbre.domain.models import ServiceUnavailable
from test_discovery import account, client
from test_mariadb_http import repository


def test_delete_only_actor_revokes_all_sessions_hides_profile_and_matches(repository):
    api = client(repository)
    first, own = account(repository, 'delete@example.com', 'Ana')
    second, other = account(repository, 'other@example.com', 'Bruno')
    from datetime import datetime, timedelta, timezone
    from lumbre.application.use_cases import token_digest
    repository.save_session(first, token_digest('another-session'), datetime.now(timezone.utc)+timedelta(hours=1))
    another = {'Authorization': 'Bearer another-session'}
    api.post(f'/api/v1/perfiles/{second}/reaccion', headers=own, json={'tipo_accion': 'like'})
    match = api.post(f'/api/v1/perfiles/{first}/reaccion', headers=other, json={'tipo_accion': 'like'}).json()['match']
    assert api.delete('/api/v1/cuenta').status_code == 401
    assert api.get('/api/v1/perfil', headers=own).status_code == 200
    assert api.delete('/api/v1/cuenta', headers=own).status_code == 204
    for headers in (own, another):
        assert api.get('/api/v1/perfil', headers=headers).status_code == 401
        assert api.delete('/api/v1/cuenta', headers=headers).status_code == 401
    assert api.get('/api/v1/perfil', headers=other).status_code == 200
    assert api.get('/api/v1/matches', headers=other).json() == []
    assert api.get('/api/v1/descubrir', headers=other).json()['perfiles'] == []
    assert api.get(f"/api/v1/matches/{match['id']}/mensajes", headers=other).status_code == 404
    assert repository.find_account('delete@example.com') is None
    with repository.transaction() as cursor:
        cursor.execute('SELECT estado,eliminado_en FROM usuarios WHERE id=%s', (first,))
        row = cursor.fetchone()
        assert row['estado'] == 'inactivo' and row['eliminado_en'] is not None
        cursor.execute('SELECT estado FROM matches WHERE id=%s', (match['id'],))
        assert cursor.fetchone()['estado'] == 'deshecho'


def test_failed_realtime_revocation_does_not_delete_account(repository):
    api = client(repository)
    first, own = account(repository, 'delete@example.com', 'Ana')
    second, other = account(repository, 'other@example.com', 'Bruno')
    api.post(f'/api/v1/perfiles/{second}/reaccion', headers=own, json={'tipo_accion': 'like'})
    api.post(f'/api/v1/perfiles/{first}/reaccion', headers=other, json={'tipo_accion': 'like'})
    def unavailable(match_id):
        raise ServiceUnavailable('Inténtalo nuevamente')
    repository.before_chat_block = unavailable
    assert api.delete('/api/v1/cuenta', headers=own).status_code == 503
    assert api.get('/api/v1/perfil', headers=own).status_code == 200
    assert len(api.get('/api/v1/matches', headers=other).json()) == 1


def test_logout_preserves_account_and_other_sessions(repository):
    api = client(repository)
    first, own = account(repository, 'logout@example.com', 'Ana')
    from datetime import datetime, timedelta, timezone
    from lumbre.application.use_cases import token_digest
    repository.save_session(first, token_digest('other-session'), datetime.now(timezone.utc)+timedelta(hours=1))
    assert api.post('/api/v1/auth/logout', headers=own).status_code == 204
    assert api.get('/api/v1/perfil', headers=own).status_code == 401
    assert api.get('/api/v1/perfil', headers={'Authorization': 'Bearer other-session'}).status_code == 200
    assert repository.find_account('logout@example.com') is not None
