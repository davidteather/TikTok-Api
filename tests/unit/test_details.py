from __future__ import annotations

import copy
import pickle
import subprocess
import sys

import pytest

from TikTokApi import TikTokApi
from TikTokApi.api.user import User
from TikTokApi.models import UserDetails, UserStats

from .conftest import load


@pytest.mark.asyncio
async def test_user_details_are_filled_by_info(api_with_fake_request):
    api, set_pages = api_with_fake_request
    set_pages([load("user_info")])
    user = api.user("therock")
    assert user.details == UserDetails()

    await user.info()

    assert user.details == UserDetails(
        id="1015",
        sec_uid="text17",
        unique_id="text19",
        nickname="text16",
        signature="text18",
        verified=True,
        private_account=False,
        stats=UserStats(
            follower_count=1005,
            following_count=1006,
            heart_count=1007,
            video_count=1008,
        ),
    )


def test_user_details_from_a_video():
    raw = load("user_videos")["itemList"][0]

    details = TikTokApi().video(data=raw).author.details

    assert details.nickname == raw["author"]["nickname"]
    assert details.verified is raw["author"]["verified"]
    assert details.stats == UserStats()


def test_stats_are_used_when_there_is_no_stats_v2():
    raw = load("user_info")
    del raw["userInfo"]["statsV2"]

    assert UserDetails.from_raw_data(raw).stats.follower_count == 7


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "text",
        [],
        {},
        {"new": 1},
        {"userInfo": "text"},
        {"userInfo": {"user": "text", "statsV2": 3}},
        {"id": None, "nickname": ["text"], "verified": "text", "stats": "text"},
        {"stats": {"followerCount": "1.2M"}},
    ],
)
def test_unexpected_data_gives_none(raw):
    assert UserDetails.from_raw_data(raw) == UserDetails()


def test_one_bad_field_does_not_lose_the_others():
    details = UserDetails.from_raw_data({"id": 5, "nickname": {}, "verified": True})

    assert details == UserDetails(id="5", verified=True)


def test_details_do_not_change_the_user():
    raw = {"id": 5, "secUid": "s", "uniqueId": "u", "verified": True}
    user = TikTokApi().user(data=raw)

    assert user.details.verified

    assert vars(user) == {
        "user_id": 5,
        "sec_uid": "s",
        "username": "u",
        "as_dict": raw,
    }
    assert user.as_dict is raw
    for copied in (copy.deepcopy(user), pickle.loads(pickle.dumps(user))):
        assert copied.details == user.details


@pytest.mark.parametrize("missing", ["id", "secUid", "uniqueId"])
def test_incomplete_data_still_raises_key_error(missing):
    raw = {"id": "1", "secUid": "s", "uniqueId": "u"}
    del raw[missing]

    with pytest.raises(KeyError, match=missing):
        TikTokApi().user(data=raw)


def test_a_script_can_use_the_name_details_for_itself():
    class MyUser(User):
        def __init__(self, *args, **kwargs):
            self.details = "mine"
            super().__init__(*args, **kwargs)

    api = type("MyApi", (TikTokApi,), {"user": MyUser})()
    user = TikTokApi().user("therock")
    user.details = "mine"

    assert api.user("therock").details == user.details == "mine"


def test_details_without_pydantic_2(monkeypatch):
    monkeypatch.delattr("TikTokApi.models")
    monkeypatch.delitem(sys.modules, "TikTokApi.models")
    monkeypatch.setitem(sys.modules, "pydantic", None)
    user = TikTokApi().user("therock")

    assert not hasattr(user, "details")
    with pytest.raises(AttributeError, match=r"pip install 'TikTokApi\[models\]'"):
        _ = user.details


def test_pydantic_is_only_imported_when_details_are_read():
    script = "import sys, TikTokApi; assert 'pydantic' not in sys.modules"

    subprocess.run([sys.executable, "-c", script], check=True)
