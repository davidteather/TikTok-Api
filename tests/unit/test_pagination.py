from __future__ import annotations

import pytest

from TikTokApi.exceptions import EmptyResponseException, InvalidResponseException

from .conftest import load


def make_video(i: int) -> dict:
    return {**load("user_videos")["itemList"][0], "id": f"video{i}"}


def make_comment(i: int) -> dict:
    return {**load("video_comments")["comments"][0], "cid": f"comment{i}"}


def make_playlist_item(i: int) -> dict:
    return {**load("user_playlists")["playList"][0], "id": f"playlist{i}"}


def make_search_user(i: int) -> dict:
    return load("search_users")["user_list"][0]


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
@pytest.mark.parametrize(
    "endpoint",
    [e for e in ENDPOINTS if e not in ("trending.videos", "video.related_videos")],
)
async def test_each_request_sends_the_cursor_of_the_page_before(
    api_with_fake_request, endpoint
):
    api, set_pages = api_with_fake_request
    call, items_key, make_item = ENDPOINTS[endpoint]
    more = {items_key: [make_item(0)], "hasMore": True, "has_more": True}
    fake = set_pages([{**more, "cursor": cursor} for cursor in (1797556411992, 7, 8)])

    assert len([item async for item in call(api, 3)]) == 3
    assert [c["params"]["cursor"] for c in fake.calls] == [0, 1797556411992, 7]


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ENDPOINTS)
async def test_never_asks_tiktok_for_more_than_30(api_with_fake_request, endpoint):
    api, set_pages = api_with_fake_request
    call, items_key, _ = ENDPOINTS[endpoint]
    fake = set_pages([{items_key: []}])

    assert [item async for item in call(api, 100)] == []
    assert int(fake.calls[0]["params"].get("count", 0)) <= 30


@pytest.mark.asyncio
async def test_stops_before_count_when_has_more_is_false(api_with_fake_request):
    api, set_pages = api_with_fake_request
    fake = set_pages([{"itemList": [make_video(0)], "hasMore": False, "cursor": 1}])

    results = [v async for v in api.user(sec_uid="sec123").videos(count=30)]

    assert len(results) == 1
    assert fake.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ENDPOINTS)
@pytest.mark.parametrize("items", [None, [], "absent"])
async def test_first_page_without_items_ends_the_list(
    api_with_fake_request, endpoint, items
):
    api, set_pages = api_with_fake_request
    call, items_key, _ = ENDPOINTS[endpoint]
    page = {"hasMore": True, "has_more": True, "cursor": 5}
    if items != "absent":
        page[items_key] = items
    fake = set_pages([page])

    assert [item async for item in call(api, 7)] == []
    assert fake.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", [e for e in ENDPOINTS if "related" not in e])
@pytest.mark.parametrize("items", [None, []])
async def test_later_page_without_items_is_skipped(
    api_with_fake_request, endpoint, items
):
    api, set_pages = api_with_fake_request
    call, items_key, make_item = ENDPOINTS[endpoint]
    pages = [[make_item(0)], items, [make_item(1)]]
    set_pages([{items_key: p, "hasMore": True, "has_more": True} for p in pages])

    assert len([item async for item in call(api, 2)]) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", [e for e in ENDPOINTS if "related" not in e])
@pytest.mark.parametrize("items", [None, [], "absent"])
async def test_five_empty_pages_in_a_row_raise(api_with_fake_request, endpoint, items):
    api, set_pages = api_with_fake_request
    call, items_key, make_item = ENDPOINTS[endpoint]
    more = {"hasMore": True, "has_more": True, "cursor": 5}
    full = {**more, items_key: [make_item(0)]}
    empty = more if items == "absent" else {**more, items_key: items}
    last = {**empty, "cursor": 6}
    fake = set_pages([full, *[empty] * 4, full, *[empty] * 4, last])

    results = []
    with pytest.raises(
        EmptyResponseException, match="5 empty pages.* 2 items"
    ) as error:
        async for item in call(api, 7):
            results.append(item)

    assert len(results) == 2
    assert fake.call_count == 11
    assert error.value.raw_response is last


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", [e for e in ENDPOINTS if "related" not in e])
async def test_fifth_empty_page_that_says_no_more_ends_the_list(
    api_with_fake_request, endpoint
):
    api, set_pages = api_with_fake_request
    call, items_key, make_item = ENDPOINTS[endpoint]
    more = {"hasMore": True, "has_more": True, "cursor": 5}
    full = {**more, items_key: [make_item(0)]}
    fake = set_pages([full, *[{**more, items_key: []}] * 4, {items_key: []}])

    assert len([item async for item in call(api, 7)]) == 1
    assert fake.call_count == 6


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ENDPOINTS)
async def test_error_code_is_raised(api_with_fake_request, endpoint):
    api, set_pages = api_with_fake_request
    set_pages([{"status_code": 5}])
    with pytest.raises(InvalidResponseException) as error:
        [item async for item in ENDPOINTS[endpoint][0](api, 7)]
    assert error.value.error_code == 5


@pytest.mark.asyncio
async def test_related_videos_skips_repeats(api_with_fake_request):
    api, set_pages = api_with_fake_request
    pages = [[0, 0, 1], [1, 2], [2, 0]]
    set_pages([{"itemList": [make_video(n) for n in page]} for page in pages])
    videos = [v.id async for v in api.video(id="1").related_videos(count=10)]
    assert videos == [make_video(n)["id"] for n in range(3)]
