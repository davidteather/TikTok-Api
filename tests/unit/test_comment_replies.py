from __future__ import annotations

import pytest


def make_comment(cid: str) -> dict:
    return {
        "cid": cid,
        "text": f"comment {cid}",
        "user": {
            "uid": "author-uid",
            "unique_id": "author-name",
            "sec_uid": "author-sec",
        },
        "digg_count": 0,
    }


@pytest.mark.asyncio
async def test_video_comments_attaches_video_id(api_with_fake_request):
    api, set_pages = api_with_fake_request
    set_pages([{"comments": [make_comment("c1")], "has_more": False, "cursor": 0}])

    video = api.video(id="video123")
    [comment] = [c async for c in video.comments(count=1)]

    assert comment.video_id == "video123"


@pytest.mark.asyncio
async def test_replies_sends_video_id_not_author_user_id(api_with_fake_request):
    api, set_pages = api_with_fake_request
    fake = set_pages(
        [
            {"comments": [make_comment("c1")], "has_more": False, "cursor": 0},
            {"comments": [make_comment("reply1")], "has_more": False, "cursor": 0},
        ]
    )

    [comment] = [c async for c in api.video(id="video123").comments(count=1)]
    [_reply] = [r async for r in comment.replies(count=1)]

    sent_params = fake.calls[1]["params"]
    assert sent_params["item_id"] == "video123"
    assert sent_params["comment_id"] == "c1"


@pytest.mark.asyncio
async def test_replies_without_video_id_raises_clear_error(api_with_fake_request):
    api, _set_pages = api_with_fake_request

    comment = api.comment(data=make_comment("c1"))

    with pytest.raises(TypeError, match="video_id"):
        async for _ in comment.replies(count=1):
            pass


@pytest.mark.asyncio
async def test_reply_comments_carry_video_id_forward(api_with_fake_request):
    api, set_pages = api_with_fake_request
    set_pages([{"comments": [make_comment("reply1")], "has_more": False, "cursor": 0}])

    comment = api.comment(data=make_comment("c1"), video_id="the-video-id")
    [reply] = [r async for r in comment.replies(count=1)]

    assert reply.video_id == "the-video-id"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("[Sticker]", True),
        ("[Sticker] 😀", True),
        ("nice video", False),
        ("that [Sticker] in the middle is just text", False),
    ],
)
def test_comment_is_sticker(api_with_fake_request, text, expected):
    api, _set_pages = api_with_fake_request
    data = {**make_comment("c1"), "text": text}

    assert api.comment(data=data).is_sticker is expected
