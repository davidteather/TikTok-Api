from __future__ import annotations

import importlib
import logging
from datetime import datetime

import pytest

from TikTokApi import TikTokApi
from TikTokApi.api.sound import Sound
from TikTokApi.exceptions import InvalidResponseException

from .conftest import load

VIDEO_LISTS = {
    "user_videos": lambda api: api.user(sec_uid="s").videos(count=2),
    "hashtag_videos": lambda api: api.hashtag(id="1").videos(count=2),
    "sound_videos": lambda api: api.sound(id="1").videos(count=2),
    "playlist_videos": lambda api: api.playlist(id="1").videos(count=2),
    "trending_videos": lambda api: api.trending.videos(count=2),
    "video_related_videos": lambda api: api.video(id="1").related_videos(count=2),
}


@pytest.mark.parametrize("module", ["comment", "search", "trending"])
def test_the_exception_can_still_be_imported_from_these_modules(module):
    imported = importlib.import_module(f"TikTokApi.api.{module}")
    assert imported.InvalidResponseException is InvalidResponseException


def user_fields(user):
    return user.user_id, user.sec_uid, user.username


@pytest.mark.asyncio
@pytest.mark.parametrize("fixture", VIDEO_LISTS)
async def test_video_fields(api_with_fake_request, caplog, fixture):
    api, set_pages = api_with_fake_request
    set_pages([load(fixture)])

    videos = [v async for v in VIDEO_LISTS[fixture](api)]

    assert len(videos) == 2
    for video, raw in zip(videos, load(fixture)["itemList"], strict=True):
        author = raw["author"]
        assert video.id == raw["id"]
        assert video.create_time == datetime.fromtimestamp(1700000000)
        assert user_fields(video.author) == (
            author["id"],
            author["secUid"],
            author["uniqueId"],
        )
        assert video.sound.id == raw["music"]["id"]
        assert [h.name for h in video.hashtags] == [
            c["title"] for c in raw.get("challenges", [])
        ]
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


@pytest.mark.asyncio
async def test_search_user_fields(api_with_fake_request):
    api, set_pages = api_with_fake_request
    set_pages([load("search_users")])

    users = [u async for u in api.search.users("name", count=2)]

    raw = [u["user_info"] for u in load("search_users")["user_list"]]
    assert [user_fields(u) for u in users] == [
        (r["uid"], r["sec_uid"], r["unique_id"]) for r in raw
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fixture, call",
    [
        ("video_comments", lambda api: api.video(id="1").comments(count=2)),
        (
            "comment_replies",
            lambda api: api.comment(
                data=load("video_comments")["comments"][0], video_id="1"
            ).replies(count=2),
        ),
    ],
)
async def test_comment_fields(api_with_fake_request, fixture, call):
    api, set_pages = api_with_fake_request
    set_pages([load(fixture)])

    comments = [c async for c in call(api)]

    assert len(comments) == 2
    for comment, raw in zip(comments, load(fixture)["comments"], strict=True):
        user = raw["user"]
        assert (comment.id, comment.text) == (raw["cid"], raw["text"])
        assert comment.likes_count == raw["digg_count"]
        assert user_fields(comment.author) == (
            user["uid"],
            user["sec_uid"],
            user["unique_id"],
        )


def test_comment_author_without_a_username(api_with_fake_request):
    api, _ = api_with_fake_request
    raw = load("video_comments")["comments"][0]
    del raw["user"]["unique_id"]
    assert api.comment(data=raw).author.username is None


@pytest.mark.asyncio
async def test_comment_author_without_a_sec_uid(api_with_fake_request):
    api, set_pages = api_with_fake_request
    page = load("video_comments")
    user = page["comments"][0]["user"]
    del user["sec_uid"]
    set_pages([page])

    comments = [c async for c in api.video(id="1").comments(count=2)]

    assert len(comments) == 2
    assert user_fields(comments[0].author) == (user["uid"], None, user["unique_id"])


@pytest.mark.asyncio
async def test_playlist_fields(api_with_fake_request):
    api, set_pages = api_with_fake_request
    set_pages([load("user_playlists"), load("playlist_info")])

    playlists = [p async for p in api.user(sec_uid="s").playlists(count=2)]
    playlist = api.playlist(id="1")
    await playlist.info()

    raw = [*load("user_playlists")["playList"], load("playlist_info")["mixInfo"]]
    for found, expected in zip([*playlists, playlist], raw, strict=True):
        creator = expected["creator"]
        assert found.id == (expected.get("id") or expected["mixId"])
        assert found.name == (expected.get("name") or expected["mixName"])
        assert found.creator.user_id == creator["id"]
        assert str(found) == f"TikTokApi.playlist(id='{found.id}')"


@pytest.mark.asyncio
async def test_info_fields(api_with_fake_request):
    api, set_pages = api_with_fake_request
    set_pages([load("user_info"), load("hashtag_info"), load("sound_info")])
    user, hashtag, sound = (
        api.user(username="x"),
        api.hashtag(name="x"),
        api.sound(id="x"),
    )
    for item in (user, hashtag, sound):
        await item.info()

    raw_user = load("user_info")["userInfo"]["user"]
    challenge = load("hashtag_info")["challengeInfo"]["challenge"]
    music = load("sound_info")["musicInfo"]["music"]
    assert user_fields(user) == (
        raw_user["id"],
        raw_user["secUid"],
        raw_user["uniqueId"],
    )
    assert (hashtag.id, hashtag.name) == (challenge["id"], challenge["title"])
    assert (sound.id, sound.title) == (music["id"], music["title"])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response, call",
    [
        ({"userInfo": {}}, lambda api: api.user(username="x").info()),
        (load("playlist_info_missing"), lambda api: api.playlist(id="1").info()),
    ],
)
async def test_info_without_data_is_raised(api_with_fake_request, response, call):
    api, set_pages = api_with_fake_request
    set_pages([response])
    with pytest.raises(InvalidResponseException):
        await call(api)


@pytest.mark.asyncio
async def test_live_stream_in_trending_logs_no_error(api_with_fake_request, caplog):
    api, set_pages = api_with_fake_request
    set_pages([load("trending_live_stream")])

    [live] = [v async for v in api.trending.videos(count=2)]

    assert "liveRoomInfo" in live.as_dict
    assert isinstance(live.sound, Sound)
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


def test_video_without_optional_data(api_with_fake_request):
    api, _ = api_with_fake_request
    raw = {
        **load("user_videos")["itemList"][0],
        "createTime": None,
        "challenges": None,
        "music": None,
    }
    video = api.video(data=raw)
    assert (video.create_time, video.hashtags) == (None, [])


@pytest.mark.asyncio
async def test_missing_setup_is_explained(api_with_fake_request):
    api, _ = api_with_fake_request
    with pytest.raises(TypeError, match="provide the name"):
        await api.hashtag(id="1").info()
    with pytest.raises(TypeError, match=r"call video.info\(\)"):
        await api.video(id="1").bytes()


def test_playlist_without_an_id_or_data_is_explained():
    with pytest.raises(TypeError, match="You must provide id parameter"):
        TikTokApi().playlist()
