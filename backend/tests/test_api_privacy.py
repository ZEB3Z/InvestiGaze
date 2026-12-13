from __future__ import annotations

import logging

from sqlalchemy import inspect, select
from starlette import formparsers

from backend.app.db.models import Submission
from backend.app.main import MAX_MULTIPART_BODY_BYTES


def test_health_lists_every_registered_stub(client):
    response = client.get('/api/v1/health')
    assert response.status_code == 200
    stubs = response.json()['stubs']
    expected = {
        'gateway.pii', 'gateway.language', 'gateway.ocr', 'gateway.image_sanitize',
        'gateway.url_guard', 'module.lexical', 'module.stylometry', 'module.contextual', 'module.word_marks',
        'module.attribution', 'module.image_forensics', 'module.consistency', 'module.retrieval', 'fuser.mean_stub_fuser',
    }
    assert expected.issubset(set(stubs))


def test_privacy_sentinel_is_not_persisted_or_logged(client, test_session_factory, caplog):
    sentinel = 'INVESTIGAZE_SENTINEL_9f6a8d2c1b'
    fake_phone = '09171234567'
    caplog.set_level(logging.DEBUG)
    response = client.post('/api/v1/analyze', data={
        'input_type': 'text',
        'text': f'{sentinel} {fake_phone} This is a sufficiently long sample claim used for the privacy check.',
    })
    assert response.status_code == 200
    with test_session_factory() as session:
        rows = session.scalars(select(Submission)).all()
        assert len(rows) == 1
        persisted = repr(rows[0].__dict__)
        assert sentinel not in persisted
        assert fake_phone not in persisted
    assert sentinel not in caplog.text
    assert fake_phone not in caplog.text

    error_response = client.post('/api/v1/analyze', data={
        'input_type': 'not-a-type',
        'text': f'{sentinel} {fake_phone}',
    })
    assert error_response.status_code == 400
    assert sentinel not in error_response.text
    assert fake_phone not in error_response.text


def test_review_storage_never_occurs_while_pii_is_stub(client, test_session_factory):
    response = client.post('/api/v1/analyze', data={
        'input_type': 'text',
        'text': 'This is a long enough text claim for the review storage safety test.',
        'store_for_review': 'true',
    })
    assert response.status_code == 200
    with test_session_factory() as session:
        names = inspect(session.get_bind()).get_table_names()
        assert 'review_items' in names
        assert session.execute(select(Submission)).scalars().first() is not None
        assert session.execute(select(Submission)).scalars().first().review_item is None


def test_url_fetch_never_runs_and_returns_501(client):
    response = client.post('/api/v1/analyze', data={
        'input_type': 'url', 'url': 'https://example.com/story', 'consent_external_fetch': 'true',
    })
    assert response.status_code == 501
    assert response.json()['error']['code'] == 'NOT_IMPLEMENTED'


def test_url_without_consent_is_rejected(client):
    response = client.post('/api/v1/analyze', data={
        'input_type': 'url', 'url': 'https://example.com/story',
    })
    assert response.status_code == 400


def test_two_megabyte_upload_stays_in_memory(client, monkeypatch):
    original = formparsers.SpooledTemporaryFile
    captured = []

    def tracking_spooled_file(*args, **kwargs):
        instance = original(*args, **kwargs)
        captured.append(instance)
        return instance

    monkeypatch.setattr(formparsers, 'SpooledTemporaryFile', tracking_spooled_file)
    payload = b'\x89PNG\r\n\x1a\n' + (b'x' * (2 * 1024 * 1024 - 8))
    response = client.post(
        '/api/v1/analyze',
        data={'input_type': 'image'},
        files={'file': ('memory-test.png', payload, 'image/png')},
    )
    assert response.status_code == 200
    assert response.json()['is_simulated'] is True
    assert captured, 'The multipart parser did not create an in-memory upload spool.'
    assert all(not getattr(spooled, '_rolled', False) for spooled in captured)
    assert formparsers.MultiPartParser.spool_max_size > 2 * 1024 * 1024
    assert MAX_MULTIPART_BODY_BYTES > 2 * 1024 * 1024


def test_text_limit_is_enforced_without_echo(client):
    response = client.post('/api/v1/analyze', data={
        'input_type': 'text', 'text': 'x' * 20_001,
    })
    assert response.status_code == 413
    assert len(response.text) < 300
