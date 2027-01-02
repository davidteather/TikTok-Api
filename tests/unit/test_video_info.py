from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from TikTokApi import TikTokApi
from TikTokApi.exceptions import InvalidResponseException

VIDEO_ID = "1234567890"


def sigi_html(state: dict) -> str:
    return (
        f'<script id="SIGI_STATE" type="application/json">{json.dumps(state)}</script>'
    )


def universal_html(desc: str, status_code: int = 0) -> str:
    payload = json.dumps(
        {
            "__DEFAULT_SCOPE__": {
                "webapp.video-detail": {
                    "statusCode": status_code,
                    "itemInfo": {"itemStruct": make_item(desc)},
                }
            }
        }
    )
    return (
        '<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">'
        f"{payload}</script>"
    )


def make_item(desc: str) -> dict:
    return {
        "id": VIDEO_ID,
        "desc": desc,
        "createTime": 1700000000,
        "author": "someuser",
    }


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.proxy = None


class FakeResponse:
    def __init__(self, text: str):
        self.text = text
        self.status_code = 200
        self.cookies = []


@pytest.fixture
def fetch_info():
    api = TikTokApi()
    api._get_session = lambda **kwargs: (0, FakeSession())

    async def fake_set_session_cookies(session, cookies):
        pass

    api.set_session_cookies = fake_set_session_cookies

    async def fetch(html: str, video_id=VIDEO_ID) -> dict:
        video = api.video(id=video_id)
        video.url = f"https://www.tiktok.com/@user/video/{VIDEO_ID}"
        with patch("TikTokApi.api.video.requests.get", return_value=FakeResponse(html)):
            return await video.info()

    return fetch


@pytest.mark.asyncio
@pytest.mark.parametrize("video_id", [VIDEO_ID, int(VIDEO_ID)])
async def test_info_uses_sigi_state_item_module_when_present(fetch_info, video_id):
    html = sigi_html({"ItemModule": {VIDEO_ID: make_item("from sigi")}})

    info = await fetch_info(html + universal_html("from universal"), video_id)

    assert info["desc"] == "from sigi"


@pytest.mark.asyncio
@pytest.mark.parametrize("state", [{}, {"ItemModule": {}}])
async def test_info_falls_back_to_universal_data_when_item_module_missing(
    fetch_info, state
):
    info = await fetch_info(sigi_html(state) + universal_html("from universal"))

    assert info["desc"] == "from universal"


@pytest.mark.asyncio
async def test_info_falls_back_when_sigi_state_absent_entirely(fetch_info):
    info = await fetch_info(universal_html("from universal only"))

    assert info["desc"] == "from universal only"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "html",
    [
        "<html><body>not tiktok data</body></html>",
        sigi_html({}),
        universal_html("unavailable", status_code=10202),
    ],
)
async def test_info_raises_when_no_usable_blob(fetch_info, html):
    with pytest.raises(InvalidResponseException):
        await fetch_info(html)


@pytest.mark.asyncio
async def test_info_does_not_block_the_event_loop():
    """info() is async; its blocking page fetch must not freeze other tasks."""
    import asyncio
    import time

    api = TikTokApi()
    api._get_session = lambda **kwargs: (0, FakeSession())

    async def fake_set_session_cookies(session, cookies):
        pass

    api.set_session_cookies = fake_set_session_cookies
    video = api.video(id=VIDEO_ID)
    video.url = f"https://www.tiktok.com/@user/video/{VIDEO_ID}"

    def slow_get(url, **kwargs):
        time.sleep(0.3)
        return FakeResponse(universal_html("slow"))

    ticks = 0

    async def ticker():
        nonlocal ticks
        for _ in range(30):
            await asyncio.sleep(0.01)
            ticks += 1

    with patch("TikTokApi.api.video.requests.get", side_effect=slow_get):
        ticker_task = asyncio.create_task(ticker())
        info = await video.info()
        ticks_while_waiting = ticks
        await ticker_task
    assert info["desc"] == "slow"
    assert ticks_while_waiting >= 10
