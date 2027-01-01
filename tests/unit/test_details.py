from __future__ import annotations

import copy
import dataclasses
import pickle
import subprocess
import sys

import pytest

from TikTokApi import TikTokApi
from TikTokApi.api.sound import Sound
from TikTokApi.api.user import User
from TikTokApi.models import SoundDetails, SoundStats, UserDetails, UserStats

from .conftest import load

ITEMS = {
    User: (
        UserDetails,
        "user_info",
        {"user_id": "id", "sec_uid": "sec_uid", "username": "unique_id"},
    ),
    Sound: (
        SoundDetails,
        "sound_info",
        {
            "id": "id",
            "title": "title",
            "duration": "duration",
            "original": "original",
            "play_url": "play_url",
            "cover_large": "cover_large",
        },
    ),
}


@pytest.fixture(params=ITEMS, ids=lambda item_class: item_class.__name__)
def item_class(request):
    return request.param


@pytest.fixture
def item(item_class):
    create = getattr(TikTokApi(), item_class.__name__.lower())
    return create(data=load(ITEMS[item_class][1]))


@pytest.mark.asyncio
async def test_user_details_are_filled_by_info(api_with_fake_request):
    api, set_pages = api_with_fake_request
    set_pages([load("user_info")])
    user = api.user("therock")
    assert user.details == UserDetails()

    await user.info()

    assert user.details.model_dump() == {
        "id": "1015",
        "sec_uid": "text17",
        "unique_id": "text19",
        "nickname": "text16",
        "signature": "text18",
        "verified": True,
        "private_account": False,
        "stats": {
            "follower_count": 1005,
            "following_count": 1006,
            "heart_count": 1007,
            "video_count": 1008,
        },
    }


def test_user_details_from_a_video():
    raw = load("user_videos")["itemList"][0]

    details = TikTokApi().video(data=raw).author.details

    assert details.nickname == raw["author"]["nickname"]
    assert details.verified is raw["author"]["verified"]
    assert details.stats == UserStats()


@pytest.mark.asyncio
async def test_sound_details_are_filled_by_info(api_with_fake_request):
    api, set_pages = api_with_fake_request
    raw = load("sound_info")
    raw["musicInfo"]["music"].update(album="album", duration=30)
    set_pages([raw])
    sound = api.sound("1376")
    assert sound.details == SoundDetails()

    await sound.info()

    assert sound.details.model_dump() == {
        "id": "1376",
        "title": "text371",
        "author_name": "text372",
        "album": "album",
        "duration": 30,
        "original": False,
        "play_url": "https://example.com/377",
        "cover_large": "https://example.com/373",
        "stats": {"video_count": 7},
    }


def test_sound_details_from_a_video_leave_out_the_videos_stats():
    raw = load("user_videos")["itemList"][0]
    raw["stats"] = {"videoCount": 5}

    sound = TikTokApi().video(data=raw).sound
    details = sound.details

    assert sound.as_dict is raw
    assert details.title == raw["music"]["title"]
    assert details.author_name == raw["music"]["authorName"]
    assert details.stats == SoundStats()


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
        {"musicInfo": "text", "music": "text"},
        {"musicInfo": {"music": "text", "stats": 3}},
        {"music": {"id": None, "title": ["text"], "duration": "text"}},
    ],
)
def test_unexpected_data_gives_none(raw):
    assert UserDetails.from_raw_data(raw) == UserDetails()
    assert SoundDetails.from_raw_data(raw) == SoundDetails()


def test_one_bad_field_does_not_lose_the_others():
    details = UserDetails.from_raw_data({"id": 5, "nickname": {}, "verified": True})

    assert details == UserDetails(id="5", verified=True)


def test_details_agree_with_the_older_attributes(item_class, item):
    _, _, names = ITEMS[item_class]
    older = {name: getattr(item, name) for name in names}

    assert None not in older.values()
    assert older == {name: getattr(item.details, names[name]) for name in names}


def test_details_do_not_change_the_item(item_class, item):
    attributes = dict(vars(item))

    details = item.details

    assert vars(item) == attributes
    assert item.as_dict == load(ITEMS[item_class][1])
    for copied in (copy.deepcopy(item), pickle.loads(pickle.dumps(item))):
        assert copied.details == details


@pytest.mark.parametrize("missing", ["id", "secUid", "uniqueId"])
def test_incomplete_data_still_raises_key_error(missing):
    raw = {"id": "1", "secUid": "s", "uniqueId": "u"}
    del raw[missing]

    with pytest.raises(KeyError, match=missing):
        TikTokApi().user(data=raw)


def test_details_cannot_be_changed(item_class):
    details = ITEMS[item_class][0]()

    with pytest.raises(ValueError, match="frozen"):
        details.id = "1"
    with pytest.raises(ValueError, match="frozen"):
        del details.id
    with pytest.raises(ValueError, match="frozen"):
        details.stats.video_count = 1


def test_a_script_can_use_the_name_details_for_itself(item_class):
    class MyItem(item_class):
        def __init__(self, *args, **kwargs):
            self.details = "mine"
            super().__init__(*args, **kwargs)

    @dataclasses.dataclass
    class Row(item_class):
        details: str
        score: int

    item = item_class("1")
    item.details = "mine"

    assert MyItem("1").details == item.details == Row("mine", 1).details == "mine"


class LazyProperty:
    def __init__(self, read):
        self.read = read

    def __get__(self, instance, owner=None):
        return self.read(instance)


@pytest.mark.parametrize("decorator", [property, LazyProperty])
@pytest.mark.parametrize("from_a_mixin", [False, True])
def test_an_error_in_a_scripts_own_details_is_not_hidden(
    decorator, from_a_mixin, item_class
):
    runs = []

    class Mine:
        @decorator
        def details(self):
            runs.append(1)
            return self.as_dict["userInfo"]

    class Inherits(item_class, Mine):
        pass

    class Defines(item_class):
        details = vars(Mine)["details"]

    item = (Inherits if from_a_mixin else Defines)("1")

    with pytest.raises(AttributeError, match="'as_dict'"):
        _ = item.details
    assert len(runs) == 1
    item.as_dict = {"userInfo": "mine"}
    assert item.details == "mine"


def test_a_loop_over_all_attributes_does_not_find_details(item_class):
    item = item_class("1")

    assert "details" not in dir(item)
    assert "details" not in item_class.__annotations__


def test_other_missing_attributes_behave_as_before(item_class):
    class Fallback:
        def __getattr__(self, name):
            return f"fallback {name}"

    class MyItem(item_class, Fallback):
        pass

    class Broken(item_class):
        @property
        def broken(self):
            return None.real_problem

    with pytest.raises(
        AttributeError, match=f"'{item_class.__name__}' object has no attribute 'nope'"
    ):
        _ = item_class("1").nope
    with pytest.raises(AttributeError, match="real_problem"):
        _ = Broken("1").broken
    assert MyItem("1").nope == "fallback nope"
    assert MyItem("1").details == "fallback details"


def test_a_failing_property_runs_only_once(item_class):
    class MyItem(item_class):
        runs = 0

        @property
        def followers(self):
            self.runs += 1
            return self.as_dict["followers"]

    item = MyItem("1")

    assert getattr(item, "followers", "missing") == "missing"
    assert item.runs == 1


@pytest.mark.parametrize("error", [AttributeError, PermissionError])
def test_a_script_that_blocks_special_names_still_works(error, item_class):
    class MyItem(item_class):
        def __getattribute__(self, name):
            if name.startswith("__"):
                raise error(f"{name} is private")
            return super().__getattribute__(name)

    item = MyItem("1")

    assert getattr(item, "as_dict", None) is None
    assert item.details == ITEMS[item_class][0]()
    with pytest.raises(error, match="__other__ is private"):
        _ = item.__other__


def test_a_script_that_hides_attributes_keeps_them_hidden(item_class):
    class MyItem(item_class):
        sec_uid = "s"

        def __getattribute__(self, name):
            if name == "sec_uid":
                raise AttributeError("sec_uid is private")
            return super().__getattribute__(name)

    item = MyItem("1")

    with pytest.raises(AttributeError, match="sec_uid is private"):
        _ = item.sec_uid
    assert item.details == ITEMS[item_class][0]()


def test_details_without_pydantic(monkeypatch, item_class):
    monkeypatch.setitem(sys.modules, "pydantic", None)
    item = item_class("1")

    assert not hasattr(item, "details")
    with pytest.raises(AttributeError, match=r"pip install 'TikTokApi\[models\]'"):
        _ = item.details


@pytest.mark.parametrize("version", ["1.10.26", "2.0b3", "2.4.2"])
def test_details_with_an_old_pydantic(monkeypatch, version, item_class):
    monkeypatch.setattr("pydantic.VERSION", version)

    with pytest.raises(AttributeError, match="needs Pydantic 2.5 or later"):
        _ = item_class("1").details


def test_pydantic_is_only_imported_when_details_are_read():
    script = "import sys, TikTokApi; assert 'pydantic' not in sys.modules"

    subprocess.run([sys.executable, "-c", script], check=True)
