from __future__ import annotations

import copy
import dataclasses
import pickle
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from typing import Callable, NamedTuple

import pytest

from TikTokApi import TikTokApi
from TikTokApi.api.comment import Comment
from TikTokApi.api.hashtag import Hashtag
from TikTokApi.api.playlist import Playlist
from TikTokApi.api.sound import Sound
from TikTokApi.api.user import User
from TikTokApi.api.video import Video
from TikTokApi.models import (
    CommentDetails,
    HashtagDetails,
    HashtagStats,
    PlaylistDetails,
    SoundDetails,
    SoundStats,
    TikTokModel,
    UserDetails,
    UserStats,
    VideoDetails,
)

from .conftest import load


class Case(NamedTuple):
    model: type[TikTokModel]
    raw: Callable[[], dict]
    details: dict
    older_names: dict


ITEMS = {
    User: Case(
        UserDetails,
        lambda: load("user_info"),
        {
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
        },
        {"user_id": "id", "sec_uid": "sec_uid", "username": "unique_id"},
    ),
    Sound: Case(
        SoundDetails,
        lambda: load("sound_info"),
        {
            "id": "1376",
            "title": "text371",
            "author_name": "text372",
            "album": "text999",
            "duration": 30,
            "original": False,
            "play_url": "https://example.com/377",
            "cover_large": "https://example.com/373",
            "stats": {"video_count": 7},
        },
        {
            "id": "id",
            "title": "title",
            "duration": "duration",
            "original": "original",
            "play_url": "play_url",
            "cover_large": "cover_large",
        },
    ),
    Hashtag: Case(
        HashtagDetails,
        lambda: load("hashtag_info"),
        {
            "id": "1237",
            "title": "text239",
            "desc": "text236",
            "stats": {"video_count": 1240, "view_count": 1241},
        },
        {"id": "id", "name": "title"},
    ),
    Video: Case(
        VideoDetails,
        lambda: load("user_videos")["itemList"][0],
        {
            "id": "1040",
            "desc": "text36",
            "create_time": datetime(2023, 11, 14, 22, 13, 20, tzinfo=timezone.utc),
            "stats": {
                "play_count": 1051,
                "digg_count": 1050,
                "comment_count": 1049,
                "share_count": 1052,
                "collect_count": 1048,
                "repost_count": 1004,
            },
        },
        {"id": "id"},
    ),
    Comment: Case(
        CommentDetails,
        lambda: load("video_comments")["comments"][0],
        {
            "cid": "1484",
            "text": "text485",
            "create_time": datetime(2023, 11, 14, 22, 13, 20, tzinfo=timezone.utc),
            "digg_count": 7,
            "reply_comment_total": 8,
            "reply_id": "1004",
            "aweme_id": "1486",
        },
        {"id": "cid", "text": "text", "likes_count": "digg_count"},
    ),
    Playlist: Case(
        PlaylistDetails,
        lambda: load("playlist_info")["mixInfo"],
        {
            "id": "1145",
            "name": "text146",
            "cover": "https://example.com/141",
            "video_count": 7,
        },
        {
            "id": "id",
            "name": "name",
            "cover_url": "cover",
            "video_count": "video_count",
        },
    ),
}


@pytest.fixture(params=ITEMS, ids=lambda item_class: item_class.__name__)
def item_class(request):
    return request.param


@pytest.fixture
def args(item_class):
    return () if item_class is Comment else ("1",)


@pytest.fixture
def item(item_class):
    create = getattr(TikTokApi(), item_class.__name__.lower())
    return create(data=ITEMS[item_class].raw())


def test_details_have_every_field(item_class, item):
    assert item.details.model_dump() == ITEMS[item_class].details


@pytest.mark.asyncio
@pytest.mark.parametrize("item_class", [User, Sound, Hashtag, Playlist])
async def test_details_are_filled_by_info(api_with_fake_request, item_class, item):
    api, set_pages = api_with_fake_request
    set_pages([load(f"{item_class.__name__.lower()}_info")])
    created = getattr(api, item_class.__name__.lower())("1")
    assert created.details == ITEMS[item_class].model()

    await created.info()

    assert created.details == item.details


def test_user_details_from_a_video():
    raw = load("user_videos")["itemList"][0]

    details = TikTokApi().video(data=raw).author.details

    assert details.nickname == raw["author"]["nickname"]
    assert details.verified is raw["author"]["verified"]
    assert details.stats == UserStats()


def test_sound_details_from_a_video_leave_out_the_videos_stats():
    raw = load("user_videos")["itemList"][0]
    raw["stats"] = raw["statsV2"] = {"videoCount": 5}

    sound = TikTokApi().video(data=raw).sound
    details = sound.details

    assert sound.as_dict is raw
    assert details.title == raw["music"]["title"]
    assert details.author_name == raw["music"]["authorName"]
    assert details.stats == SoundStats()


def test_hashtag_details_from_a_video():
    raw = load("hashtag_videos")["itemList"][0]

    details = TikTokApi().video(data=raw).hashtags[0].details

    assert details.title == raw["challenges"][0]["title"]
    assert details.desc == raw["challenges"][0]["desc"]
    assert details.stats == HashtagStats()


def test_video_details_are_the_same_moment_as_the_older_create_time():
    raw = load("user_videos")["itemList"][0]
    raw["createTime"] = str(raw["createTime"])

    video = TikTokApi().video(data=raw)

    assert video.details.create_time.utcoffset() == timedelta(0)
    assert video.details.create_time.timestamp() == video.create_time.timestamp()


def test_comment_details_of_a_reply():
    raw = load("comment_replies")["comments"][0]

    details = TikTokApi().comment(data=raw).details

    assert details.reply_id == raw["reply_id"]
    assert details.reply_comment_total is None


@pytest.mark.parametrize("wrap", [lambda raw: raw, lambda raw: {"mixInfo": raw}])
def test_playlist_details_use_the_same_other_names_as_the_older_attributes(wrap):
    raw = load("playlist_info")["mixInfo"]
    raw |= {"id": "", "mixId": "2", "name": None, "mixName": "other"}

    playlist = TikTokApi().playlist(id="1", data=wrap(raw))

    assert (playlist.details.id, playlist.details.name) == ("2", "other")
    assert (playlist.id, playlist.name) == ("2", "other")


def test_sound_details_and_older_attributes_prefer_the_same_music():
    raw = load("sound_info")
    raw["music"] = {"id": "2", "title": "other"}

    sound = TikTokApi().sound(data=raw)

    assert sound.details.id == sound.id == "2"


def test_stats_are_used_when_there_is_no_stats_v2():
    user, hashtag, video = (ITEMS[c].raw() for c in (User, Hashtag, Video))
    del user["userInfo"]["statsV2"], hashtag["challengeInfo"]["statsV2"]
    del video["statsV2"]

    assert UserDetails.from_raw_data(user).stats.follower_count == 7
    assert HashtagDetails.from_raw_data(hashtag).stats.view_count == 7
    assert VideoDetails.from_raw_data(video).stats.play_count == 7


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
        {"challengeInfo": "text"},
        {"challengeInfo": {"challenge": "text", "statsV2": 3}},
        {"createTime": "text", "desc": ["text"], "statsV2": "text"},
        {"createTime": 10**30, "statsV2": {"playCount": "1.2M"}},
        {"music": {"id": None, "title": ["text"], "duration": "text"}},
        {"mixInfo": "text"},
        {"mixInfo": {"mixId": ["text"], "name": ["text"], "videoCount": "1.2M"}},
        {"cid": None, "text": ["text"], "create_time": "text", "digg_count": "1.2M"},
    ],
)
def test_unexpected_data_gives_none(raw):
    assert UserDetails.from_raw_data(raw) == UserDetails()
    assert SoundDetails.from_raw_data(raw) == SoundDetails()
    assert HashtagDetails.from_raw_data(raw) == HashtagDetails()
    assert VideoDetails.from_raw_data(raw) == VideoDetails()
    assert CommentDetails.from_raw_data(raw) == CommentDetails()
    assert PlaylistDetails.from_raw_data(raw) == PlaylistDetails()


def test_one_bad_field_does_not_lose_the_others():
    details = UserDetails.from_raw_data({"id": 5, "nickname": {}, "verified": True})

    assert details == UserDetails(id="5", verified=True)


def test_details_agree_with_the_older_attributes(item_class, item):
    names = ITEMS[item_class].older_names
    older = {name: getattr(item, name) for name in names}

    assert None not in older.values()
    assert older == {name: getattr(item.details, names[name]) for name in names}


def test_details_do_not_change_the_item(item_class, item):
    attributes = dict(vars(item))

    details = item.details

    assert vars(item) == attributes
    assert item.as_dict == ITEMS[item_class].raw()
    for copied in (copy.deepcopy(item), pickle.loads(pickle.dumps(item))):
        assert copied.details == details


@pytest.mark.parametrize("missing", ["id", "secUid", "uniqueId"])
def test_incomplete_data_still_raises_key_error(missing):
    raw = {"id": "1", "secUid": "s", "uniqueId": "u"}
    del raw[missing]

    with pytest.raises(KeyError, match=missing):
        TikTokApi().user(data=raw)


def test_details_cannot_be_changed(item_class):
    details = ITEMS[item_class].model()

    for model in (details, getattr(details, "stats", details)):
        name = next(iter(type(model).model_fields))
        with pytest.raises(ValueError, match="frozen"):
            setattr(model, name, 1)
        with pytest.raises(ValueError, match="frozen"):
            delattr(model, name)


def test_a_script_can_use_the_name_details_for_itself(item_class, args):
    class MyItem(item_class):
        def __init__(self, *args, **kwargs):
            self.details = "mine"
            super().__init__(*args, **kwargs)

    @dataclasses.dataclass
    class Row(item_class):
        details: str
        score: int

    item = item_class(*args)
    item.details = "mine"

    assert MyItem(*args).details == item.details == Row("mine", 1).details == "mine"


class LazyProperty:
    def __init__(self, read):
        self.read = read

    def __get__(self, instance, owner=None):
        return self.read(instance)


@pytest.mark.parametrize("decorator", [property, LazyProperty])
@pytest.mark.parametrize("from_a_mixin", [False, True])
def test_an_error_in_a_scripts_own_details_is_not_hidden(
    decorator, from_a_mixin, item_class, args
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

    item = (Inherits if from_a_mixin else Defines)(*args)

    with pytest.raises(AttributeError, match="'as_dict'"):
        _ = item.details
    assert len(runs) == 1
    item.as_dict = {"userInfo": "mine"}
    assert item.details == "mine"


def test_a_loop_over_all_attributes_does_not_find_details(item_class, args):
    item = item_class(*args)

    assert "details" not in dir(item)
    assert "details" not in item_class.__annotations__


def test_other_missing_attributes_behave_as_before(item_class, args):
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
        _ = item_class(*args).nope
    with pytest.raises(AttributeError, match="real_problem"):
        _ = Broken(*args).broken
    assert MyItem(*args).nope == "fallback nope"
    assert MyItem(*args).details == "fallback details"


def test_a_mixin_with_its_own_lookup_is_still_used(item_class, args):
    class Mixin:
        def __getattribute__(self, name):
            return "mixed" if name == "extra" else super().__getattribute__(name)

    class MyItem(item_class, Mixin):
        pass

    assert MyItem(*args).extra == "mixed"
    assert MyItem(*args).details == ITEMS[item_class].model()


def test_a_failing_property_runs_only_once(item_class, args):
    class MyItem(item_class):
        runs = 0

        @property
        def followers(self):
            self.runs += 1
            return self.as_dict["followers"]

    item = MyItem(*args)

    assert getattr(item, "followers", "missing") == "missing"
    assert item.runs == 1


@pytest.mark.parametrize("error", [AttributeError, PermissionError])
def test_a_script_that_blocks_special_names_still_works(error, item_class, args):
    class MyItem(item_class):
        def __getattribute__(self, name):
            if name.startswith("__"):
                raise error(f"{name} is private")
            return super().__getattribute__(name)

    item = MyItem(*args)

    assert getattr(item, "as_dict", None) is None
    assert item.details == ITEMS[item_class].model()
    with pytest.raises(error, match="__other__ is private"):
        _ = item.__other__


def test_a_script_that_hides_attributes_keeps_them_hidden(item_class, args):
    class MyItem(item_class):
        sec_uid = "s"

        def __getattribute__(self, name):
            if name == "sec_uid":
                raise AttributeError("sec_uid is private")
            return super().__getattribute__(name)

    item = MyItem(*args)

    with pytest.raises(AttributeError, match="sec_uid is private"):
        _ = item.sec_uid
    assert item.details == ITEMS[item_class].model()


def test_details_without_pydantic(monkeypatch, item_class, args):
    monkeypatch.setitem(sys.modules, "pydantic", None)
    item = item_class(*args)

    assert not hasattr(item, "details")
    with pytest.raises(AttributeError, match=r"pip install 'TikTokApi\[models\]'"):
        _ = item.details


@pytest.mark.parametrize("version", ["1.10.26", "2.0b3", "2.4.2"])
def test_details_with_an_old_pydantic(monkeypatch, version, item_class, args):
    monkeypatch.setattr("pydantic.VERSION", version)

    with pytest.raises(AttributeError, match="needs Pydantic 2.5 or later"):
        _ = item_class(*args).details


def test_pydantic_is_only_imported_when_details_are_read():
    script = "import sys, TikTokApi; assert 'pydantic' not in sys.modules"

    subprocess.run([sys.executable, "-c", script], check=True)
