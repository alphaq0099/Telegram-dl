import asyncio
from datetime import datetime
from types import SimpleNamespace

import pytest
from hypothesis import given
from hypothesis import strategies as st

from utils import download

FORBIDDEN_CHARS = set('\\/*?:"<>|')


@given(raw=st.text(max_size=200))
def test_clean_filename_removes_forbidden_chars(raw):
    cleaned = download.clean_filename(raw)
    assert not (set(cleaned) & FORBIDDEN_CHARS)


@pytest.mark.asyncio
async def test_token_bucket_limiter_unlimited_and_set_rate():
    limiter = download.TokenBucketLimiter(0)
    await limiter.consume(10_000_000)

    limiter.set_rate(100)  # 100 KB/s -> capacity 200 KB min 1 MB
    assert limiter.rate == 100 * 1024
    assert limiter.capacity == 1024 * 1024
    assert limiter.tokens <= limiter.capacity


@pytest.mark.asyncio
async def test_token_bucket_limiter_sleeps_when_empty(monkeypatch):
    slept = []

    async def fake_sleep(delay):
        slept.append(delay)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    limiter = download.TokenBucketLimiter(10)  # 10 KB/s
    limiter.tokens = 0
    await limiter.consume(5 * 1024)  # 5 KB -> ~0.5s

    assert len(slept) == 1
    assert slept[0] == pytest.approx(0.5, rel=0.2)


@pytest.mark.asyncio
async def test_get_download_semaphore_stable_when_acquired(monkeypatch):
    monkeypatch.setattr(
        download, "get_config", lambda: {"max_concurrent_downloads": 3}
    )
    monkeypatch.setattr(download, "_download_semaphore", None)
    if hasattr(download, "_download_semaphore_limit"):
        monkeypatch.setattr(download, "_download_semaphore_limit", None)

    sem1 = await download.get_download_semaphore()
    await sem1.acquire()
    try:
        sem2 = await download.get_download_semaphore()
        assert sem2 is sem1
        assert sem2._value == 2
    finally:
        sem1.release()

    # Changing configured limit creates a new semaphore with the new limit
    monkeypatch.setattr(
        download, "get_config", lambda: {"max_concurrent_downloads": 5}
    )
    sem3 = await download.get_download_semaphore()
    assert sem3 is not sem1
    assert sem3._value == 5


@pytest.mark.parametrize(
    "bad_template",
    [
        "{unknown_key}_{filename}",
        "{chat_id}_{unclosed",
        "{0}_{filename}",
    ],
)
def test_get_media_filename_invalid_template_fallback(monkeypatch, bad_template):
    monkeypatch.setattr(
        download, "get_config", lambda: {"file_name_template": bad_template}
    )
    msg = SimpleNamespace(
        id=42,
        date=datetime(2026, 1, 2, 3, 4, 5),
        media=object(),
        file=SimpleNamespace(name="report.pdf", ext=".pdf"),
        photo=None,
        video=None,
        gif=None,
        audio=None,
        voice=None,
        sticker=None,
        document=object(),
    )

    result = download.get_media_filename(msg, "12345")
    assert result == "12345_42_20260102_030405_report.pdf"
