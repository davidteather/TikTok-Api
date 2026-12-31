import logging
import os

import pytest

from TikTokApi import TikTokApi

pytestmark = pytest.mark.live

ms_token = os.environ.get("ms_token", None)
headless = os.environ.get("headless", "True").lower() == "true"


@pytest.mark.asyncio
async def test_hashtag_videos():
    api = TikTokApi(logging_level=logging.INFO)
    async with api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
            headless=headless,
        )
        tag = api.hashtag(name="cooking")
        video_count = 0
        async for _video in tag.videos(count=30):
            video_count += 1

        assert video_count >= 30


@pytest.mark.asyncio
async def test_hashtag_videos_multi_page():
    api = TikTokApi(logging_level=logging.INFO)
    async with api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
            headless=headless,
        )
        tag = api.hashtag(name="cooking", id="18973")
        video_count = 0
        async for _video in tag.videos(count=100):
            video_count += 1

        assert video_count >= 30


@pytest.mark.asyncio
async def test_hashtag_info():
    api = TikTokApi(logging_level=logging.INFO)
    async with api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
            headless=headless,
        )
        tag = api.hashtag(name="cooking")
        await tag.info()

        assert tag.id == "18973"
        assert tag.name == "cooking"


@pytest.mark.asyncio
async def test_non_latin1():
    api = TikTokApi(logging_level=logging.INFO)
    async with api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
            headless=headless,
        )
        tag = api.hashtag(name="селфи")
        await tag.info()

        assert tag.name == "селфи"
        assert tag.id == "4385126"
