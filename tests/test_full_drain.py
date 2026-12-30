import asyncio
import time
from types import SimpleNamespace

import pytest

from modules import full


class _FakeClient:
    def __init__(self, messages, cancel_after=None):
        self._messages = messages
        self._cancel_after = cancel_after

    async def iter_messages(self, entity, limit=None):
        count = 0
        for msg in self._messages:
            if limit is not None and count >= limit:
                break
            yield msg
            count += 1
            if self._cancel_after is not None and count >= self._cancel_after:
                raise asyncio.CancelledError("cancelled during iteration")


@pytest.mark.asyncio
async def test_download_full_drains_all_queued_messages(monkeypatch):
    entity = SimpleNamespace(id=12345, title="Test Chat", username=None)
    messages = [SimpleNamespace(id=i, media=object()) for i in range(1, 9)]
    fake_client = _FakeClient(messages)

    downloaded = []

    async def fake_resolve(_client, _chat_input):
        return entity

    async def fake_download(_client, msg, chat_id, override_types=None):
        await asyncio.sleep(0.02)
        downloaded.append(msg.id)
        return True, f"/tmp/{msg.id}.bin"

    monkeypatch.setattr(full, "resolve_chat_entity", fake_resolve)
    monkeypatch.setattr(full, "download_message_media", fake_download)
    monkeypatch.setattr(full, "get_config", lambda: {"max_concurrent_downloads": 2})

    ok = await full.download_full(fake_client, "12345")

    assert ok is True
    assert sorted(downloaded) == [1, 2, 3, 4, 5, 6, 7, 8]


@pytest.mark.asyncio
async def test_download_full_cancels_promptly_on_cancelled_error(monkeypatch):
    entity = SimpleNamespace(id=12345, title="Test Chat", username=None)
    messages = [SimpleNamespace(id=i, media=object()) for i in range(1, 5)]
    fake_client = _FakeClient(messages, cancel_after=1)

    cancelled_workers = 0

    async def fake_resolve(_client, _chat_input):
        return entity

    async def fake_download(_client, msg, chat_id, override_types=None):
        nonlocal cancelled_workers
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            cancelled_workers += 1
            raise
        return True, f"/tmp/{msg.id}.bin"

    monkeypatch.setattr(full, "resolve_chat_entity", fake_resolve)
    monkeypatch.setattr(full, "download_message_media", fake_download)
    monkeypatch.setattr(full, "get_config", lambda: {"max_concurrent_downloads": 2})

    started = time.monotonic()
    ok = await full.download_full(fake_client, "12345")
    elapsed = time.monotonic() - started

    assert ok is False
    assert elapsed < 1.0
