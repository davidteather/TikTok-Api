from __future__ import annotations

import pytest


def make_video(i: int) -> dict:
    return {
        "id": f"video{i}",
        "createTime": 1700000000,
        "stats": {},
        "author": "someuser",
        "challenges": [],
        "music": {"id": f"sound{i}"},
    }


def make_comment(i: int) -> dict:
    return {
        "cid": f"comment{i}",
        "text": f"comment body {i}",
        "user": {"uid": "1", "unique_id": "commenter", "sec_uid": "s1"},
        "digg_count": 0,
    }


def make_playlist_item(i: int) -> dict:
    return {
        "id": f"playlist{i}",
        "name": f"Playlist {i}",
        "videoCount": 5,
        "creator": {"id": "1", "secUid": "s1", "uniqueId": "creator"},
        "cover": "https://example.com/cover.jpg",
    }


def make_search_user(i: int) -> dict:
    return {
        "user_info": {
            "sec_uid": f"sec{i}",
            "user_id": f"id{i}",
            "unique_id": f"user{i}",
        }
    }


ENDPOINTS = {
    "user.videos": (
        lambda api, count: api.user(sec_uid="sec123").videos(count=count),
        "itemList",
        make_video,
    ),
    "user.liked": (
        lambda api, count: api.user(sec_uid="sec123").liked(count=count),
        "itemList",
        make_video,
    ),
    "user.playlists": (
        lambda api, count: api.user(sec_uid="sec123").playlists(count=count),
        "playList",
        make_playlist_item,
    ),
    "hashtag.videos": (
        lambda api, count: api.hashtag(id="tag123").videos(count=count),
        "itemList",
        make_video,
    ),
    "sound.videos": (
        lambda api, count: api.sound(id="sound123").videos(count=count),
        "itemList",
        make_video,
    ),
    "playlist.videos": (
        lambda api, count: api.playlist(id="playlist123").videos(count=count),
        "itemList",
        make_video,
    ),
    "trending.videos": (
        lambda api, count: api.trending.videos(count=count),
        "itemList",
        make_video,
    ),
    "search.users": (
        lambda api, count: api.search.users("david", count=count),
        "user_list",
        make_search_user,
    ),
    "search.search_type(item)": (
        lambda api, count: api.search.search_type("david", "item", count=count),
        "item_list",
        make_video,
    ),
    "video.comments": (
        lambda api, count: api.video(id="video123").comments(count=count),
        "comments",
        make_comment,
    ),
    "video.related_videos": (
        lambda api, count: api.video(id="video123").related_videos(count=count),
        "itemList",
        make_video,
    ),
    "comment.replies": (
        lambda api, count: api.comment(
            data=make_comment(0), video_id="video123"
        ).replies(count=count),
        "comments",
        make_comment,
    ),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ENDPOINTS)
@pytest.mark.parametrize(
    "count, expected_requests", [(0, 0), (1, 1), (5, 1), (7, 2), (10, 2)]
)
async def test_yields_exactly_count(
    api_with_fake_request, endpoint, count, expected_requests
):
    api, set_pages = api_with_fake_request
    call, items_key, make_item = ENDPOINTS[endpoint]
    fake = set_pages(
        [
            {
                items_key: [make_item(i) for i in range(start, start + 5)],
                "hasMore": True,
                "has_more": True,
                "cursor": start + 5,
            }
            for start in (0, 5)
        ]
    )

    results = [item async for item in call(api, count)]

    assert len(results) == count
    assert fake.call_count == expected_requests


@pytest.mark.asyncio
async def test_stops_before_count_when_has_more_is_false(api_with_fake_request):
    api, set_pages = api_with_fake_request
    fake = set_pages([{"itemList": [make_video(0)], "hasMore": False, "cursor": 1}])

    results = [v async for v in api.user(sec_uid="sec123").videos(count=30)]

    assert len(results) == 1
    assert fake.call_count == 1
