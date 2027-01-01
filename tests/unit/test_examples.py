from __future__ import annotations

import runpy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, create_autospec

import pytest

from TikTokApi import TikTokApi
from TikTokApi.tiktok import TikTokPlaywrightSession

from .conftest import load
from .test_video_info import VIDEO_ID, universal_html

EXAMPLES = sorted((Path(__file__).parents[2] / "examples").glob("*.py"))
RESPONSES = {
    "user/detail": "user_info",
    "user/playlist": "user_playlists",
    "post/item_list": "user_videos",
    "recommend/item_list": "trending_videos",
    "comment/list": "video_comments",
    "comment/list/reply": "comment_replies",
    "related/item_list": "video_related_videos",
    "music/item_list": "sound_videos",
    "challenge/detail": "hashtag_info",
    "challenge/item_list": "hashtag_videos",
    "mix/item_list": "playlist_videos",
    "search/user/full": "search_users",
}


async def make_request(self, url, params=None, **kwargs):
    assert url.endswith("/"), "TikTok's page only signs URLs that end in a slash"
    endpoint = url.removeprefix("https://www.tiktok.com/api/").removesuffix("/")
    if endpoint == "search/item/full":
        return {"status_code": 2483, "status_msg": "Please login your account first"}
    return load(RESPONSES[endpoint])


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda path: path.stem)
def test_example_runs(example, monkeypatch, tmp_path, capsys):
    page = SimpleNamespace(
        url=f"https://www.tiktok.com/@user/video/{VIDEO_ID}",
        text=universal_html("caption"),
        status_code=200,
        cookies=[],
        content=b"video",
    )
    session = TikTokPlaywrightSession(AsyncMock(), AsyncMock(), headers={})
    monkeypatch.setattr(
        TikTokApi, "create_sessions", create_autospec(TikTokApi.create_sessions)
    )
    monkeypatch.setattr(TikTokApi, "_get_session", lambda self, **kwargs: (0, session))
    monkeypatch.setattr(TikTokApi, "make_request", make_request)
    monkeypatch.setattr("requests.get", lambda url, **kwargs: page)
    monkeypatch.setattr("requests.head", lambda url, **kwargs: page)
    for name in ("WEBSHARE_API_KEY", "BRIGHTDATA_API_KEY", "BRIGHTDATA_ZONE"):
        monkeypatch.setenv(name, "test")
    monkeypatch.chdir(tmp_path)

    runpy.run_path(str(example), run_name="__main__")

    assert capsys.readouterr().out
