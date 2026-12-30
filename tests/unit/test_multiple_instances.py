from __future__ import annotations

import copy
import pickle

import pytest

from TikTokApi import TikTokApi
from TikTokApi.api.user import User
from TikTokApi.api.video import Video

from .conftest import FakeRequester

MODELS = [
    "user",
    "video",
    "sound",
    "hashtag",
    "comment",
    "trending",
    "search",
    "playlist",
]

USER = {"id": "1", "uniqueId": "a", "secUid": "s"}
VIDEO = {"id": "1", "createTime": 1700000000, "author": USER}


@pytest.fixture
def two_apis():
    return TikTokApi(), TikTokApi()


@pytest.mark.parametrize("name", MODELS)
def test_each_instance_keeps_its_own_parent(two_apis, name):
    first, second = two_apis
    assert getattr(first, name).parent is first
    assert getattr(second, name).parent is second


@pytest.mark.asyncio
async def test_user_videos_use_the_instance_that_made_the_user(two_apis):
    first, second = two_apis
    first.make_request = FakeRequester([{"itemList": [VIDEO], "hasMore": False}])
    second.make_request = FakeRequester([])

    user = first.user(username="a", user_id="1", sec_uid="s")
    videos = [video async for video in user.videos(count=1)]

    assert first.make_request.call_count == 1
    assert videos[0].parent is first
    assert videos[0].author.parent is first


@pytest.mark.asyncio
async def test_trending_uses_its_own_instance(two_apis):
    first, second = two_apis
    first.make_request = FakeRequester([{"itemList": [VIDEO], "hasMore": False}])
    second.make_request = FakeRequester([])

    videos = [video async for video in first.trending.videos(count=1)]

    assert first.make_request.call_count == 1
    assert videos[0].parent is first


@pytest.mark.asyncio
async def test_search_uses_its_own_instance(two_apis):
    first, second = two_apis
    user = {"user_info": {"sec_uid": "s", "user_id": "1", "unique_id": "a"}}
    first.make_request = FakeRequester([{"user_list": [user]}])
    second.make_request = FakeRequester([])

    users = [found async for found in first.search.users("a", count=1)]

    assert first.make_request.call_count == 1
    assert users[0].parent is first


def test_incomplete_playlist_logs_to_its_own_instance(two_apis, monkeypatch):
    first, _ = two_apis
    errors = []
    monkeypatch.setattr(first.logger, "error", errors.append)

    first.playlist(data={"id": "1", "creator": USER})

    assert any("Failed to create Playlist" in error for error in errors)


def test_objects_are_still_instances_of_the_public_classes(two_apis):
    first, _ = two_apis
    assert isinstance(first.user(username="a"), User)
    assert isinstance(first.video(id="1"), Video)
    assert type(first.user(username="a")).__name__ == "User"


def test_copies_keep_their_instance(two_apis):
    first, _ = two_apis
    user = first.user(username="a")
    assert copy.copy(user).parent is first
    assert copy.deepcopy(user).parent is first


@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
def test_objects_can_still_be_pickled(two_apis, protocol):
    first, _ = two_apis
    video = first.video(data=VIDEO)

    loaded = pickle.loads(pickle.dumps(video, protocol=protocol))

    assert type(loaded) is Video
    assert loaded.id == "1"
    assert loaded.author.username == "a"
