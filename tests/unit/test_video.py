from __future__ import annotations

import copy
from unittest.mock import patch

import pytest

from TikTokApi import TikTokApi


class FakeSession:
    def __init__(self, headers):
        self.headers = headers
        self.proxy = None


class FakeResponse:
    content = b"binary-data"


@pytest.mark.asyncio
@pytest.mark.parametrize("session_headers", [{"user-agent": "original-ua"}, None])
async def test_bytes_does_not_mutate_session_headers(session_headers):
    api = TikTokApi()
    fake_session = FakeSession(copy.copy(session_headers))
    api._get_session = lambda **kwargs: (0, fake_session)

    async def fake_get_session_cookies(session):
        return {}

    api.get_session_cookies = fake_get_session_cookies

    video = api.video(
        data={
            "id": "vid1",
            "createTime": 1700000000,
            "stats": {},
            "author": "someuser",
            "challenges": [],
            "video": {"downloadAddr": "https://example.com/video.mp4"},
        }
    )

    with patch(
        "TikTokApi.api.video.requests.get", return_value=FakeResponse()
    ) as fake_get:
        result = await video.bytes()

    assert result == b"binary-data"
    assert fake_get.call_args.kwargs["headers"] == {
        **(session_headers or {}),
        "range": "bytes=0-",
        "accept-encoding": "identity;q=1, *;q=0",
        "referer": "https://www.tiktok.com/",
    }
    assert fake_session.headers == session_headers
