from __future__ import annotations

import copy
import dataclasses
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
        {"id": 10**5000},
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


def test_details_cannot_be_changed():
    with pytest.raises(ValueError, match="frozen"):
        UserDetails().id = "1"
    with pytest.raises(ValueError, match="frozen"):
        del UserDetails().id


def test_a_script_can_use_the_name_details_for_itself():
    class MyUser(User):
        def __init__(self, *args, **kwargs):
            self.details = "mine"
            super().__init__(*args, **kwargs)

    @dataclasses.dataclass
    class Row(User):
        details: str
        score: int

    user = TikTokApi().user("therock")
    user.details = "mine"

    assert MyUser("therock").details == user.details == Row("mine", 1).details == "mine"


class LazyProperty:
    def __init__(self, read):
        self.read = read

    def __get__(self, instance, owner=None):
        return self.read(instance)


@pytest.mark.parametrize("decorator", [property, LazyProperty])
@pytest.mark.parametrize("from_a_mixin", [False, True])
def test_an_error_in_a_scripts_own_details_is_not_hidden(decorator, from_a_mixin):
    class Mine:
        @decorator
        def details(self):
            return self.as_dict["userInfo"]

    class Inherits(User, Mine):
        pass

    class Defines(User):
        details = vars(Mine)["details"]

    user = (Inherits if from_a_mixin else Defines)("therock")

    with pytest.raises(AttributeError, match="'as_dict'"):
        _ = user.details
    user.as_dict = {"userInfo": "mine"}
    assert user.details == "mine"


def test_a_loop_over_all_attributes_does_not_find_details():
    user = TikTokApi().user(data={"id": "1", "secUid": "s", "uniqueId": "u"})

    assert "details" not in dir(user)
    assert "details" not in User.__annotations__


def test_other_missing_attributes_behave_as_before():
    class Fallback:
        def __getattr__(self, name):
            return f"fallback {name}"

    class MyUser(User, Fallback):
        pass

    class Broken(User):
        @property
        def broken(self):
            return None.real_problem

    with pytest.raises(AttributeError, match="'User' object has no attribute 'nope'"):
        _ = TikTokApi().user("therock").nope
    with pytest.raises(AttributeError, match="real_problem"):
        _ = Broken("therock").broken
    assert MyUser("therock").nope == "fallback nope"
    assert MyUser("therock").details == "fallback details"


def test_a_property_that_only_fails_once_still_fails():
    class MyUser(User):
        tried = False

        @property
        def followers(self):
            if not self.tried:
                self.tried = True
                return self.as_dict["followers"]

    assert getattr(MyUser("therock"), "followers", "missing") == "missing"


@pytest.mark.parametrize("error", [AttributeError, PermissionError])
def test_a_script_that_blocks_special_names_still_works(error):
    class MyUser(User):
        def __getattribute__(self, name):
            if name.startswith("__"):
                raise error(f"{name} is private")
            return super().__getattribute__(name)

    user = MyUser("therock")

    assert getattr(user, "as_dict", None) is None
    assert user.details == UserDetails()
    with pytest.raises(error, match="__other__ is private"):
        _ = user.__other__


def test_a_script_that_hides_attributes_keeps_them_hidden():
    class MyUser(User):
        def __getattribute__(self, name):
            if name == "sec_uid":
                raise AttributeError("sec_uid is private")
            return super().__getattribute__(name)

    user = MyUser("therock")

    with pytest.raises(AttributeError, match="sec_uid is private"):
        _ = user.sec_uid
    assert user.details == UserDetails()


def test_details_without_pydantic(monkeypatch):
    monkeypatch.setitem(sys.modules, "pydantic", None)
    user = TikTokApi().user("therock")

    assert not hasattr(user, "details")
    with pytest.raises(AttributeError, match=r"pip install 'TikTokApi\[models\]'"):
        _ = user.details


@pytest.mark.parametrize("version", ["1.10.26", "2.0b3", "2.4.2"])
def test_details_with_an_old_pydantic(monkeypatch, version):
    monkeypatch.setattr("pydantic.VERSION", version)

    with pytest.raises(AttributeError, match="needs Pydantic 2.5 or later"):
        _ = TikTokApi().user("therock").details


def test_pydantic_is_only_imported_when_details_are_read():
    script = "import sys, TikTokApi; assert 'pydantic' not in sys.modules"

    subprocess.run([sys.executable, "-c", script], check=True)
