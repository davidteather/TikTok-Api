from __future__ import annotations

import abc
import asyncio
import copy
import copyreg
import dataclasses
import functools
import io
import logging
import pickle
import subprocess
import sys
from unittest import mock

import pytest

from TikTokApi import TikTokApi
from TikTokApi.api.comment import Comment
from TikTokApi.api.hashtag import Hashtag
from TikTokApi.api.playlist import Playlist
from TikTokApi.api.search import Search
from TikTokApi.api.sound import Sound
from TikTokApi.api.trending import Trending
from TikTokApi.api.user import User
from TikTokApi.api.video import Video

from .conftest import load

ENDPOINTS = {
    "user": User,
    "video": Video,
    "sound": Sound,
    "hashtag": Hashtag,
    "comment": Comment,
    "playlist": Playlist,
    "search": Search,
    "trending": Trending,
}
OBJECTS = (User, Video, Sound, Hashtag, Comment, Playlist)
RESPONSES = {
    "/api/recommend/item_list/": "trending_videos",
    "/api/search/user/full/": "search_users",
    "/api/user/detail/": "user_info",
    "/api/user/playlist/": "user_playlists",
    "/api/post/item_list/": "user_videos",
    "/api/favorite/item_list/": "user_videos",
    "/api/mix/detail/": "playlist_info",
    "/api/mix/item_list/": "playlist_videos",
    "/api/challenge/detail/": "hashtag_info",
    "/api/challenge/item_list/": "hashtag_videos",
    "/api/music/detail/": "sound_info",
    "/api/music/item_list/": "sound_videos",
    "/api/comment/list/": "video_comments",
    "/api/comment/list/reply/": "comment_replies",
    "/api/related/item_list/": "video_related_videos",
}
VIDEO = {
    "id": "1",
    "author": {"id": "2", "secUid": "s", "uniqueId": "u"},
    "music": {"id": "3"},
    "challenges": [{"id": "4", "title": "t"}],
}


async def replies(api):
    async for comment in api.video(id="1").comments(count=1):
        async for reply in comment.replies(count=2):
            yield reply


async def creator_playlists(api):
    playlist = api.playlist(id="1")
    await playlist.info()
    async for found in playlist.creator.playlists(count=2):
        yield found


async def info(item):
    await item.info()
    yield item


LISTINGS = {
    "trending.videos": lambda api: api.trending.videos(count=2),
    "search.users": lambda api: api.search.users("x", count=2),
    "search.search_type": lambda api: api.search.search_type("x", "user", count=2),
    "user.info": lambda api: info(api.user(username="x")),
    "user.videos": lambda api: api.user(sec_uid="x").videos(count=2),
    "user.liked": lambda api: api.user(sec_uid="x").liked(count=2),
    "user.playlists": lambda api: api.user(sec_uid="x").playlists(count=2),
    "playlist.creator": creator_playlists,
    "playlist.videos": lambda api: api.playlist(id="1").videos(count=2),
    "hashtag.info": lambda api: info(api.hashtag(name="x")),
    "hashtag.videos": lambda api: api.hashtag(id="1").videos(count=2),
    "sound.info": lambda api: info(api.sound(id="1")),
    "sound.videos": lambda api: api.sound(id="1").videos(count=2),
    "video.comments": lambda api: api.video(id="1").comments(count=2),
    "video.related_videos": lambda api: api.video(id="1").related_videos(count=2),
    "comment.replies": replies,
}


def fake_api(cls=TikTokApi):
    api = cls()
    api.requests = 0

    async def make_request(url, **kwargs):
        api.requests += 1
        await asyncio.sleep(0)
        return load(RESPONSES[url.removeprefix("https://www.tiktok.com")])

    api.make_request = make_request
    return api


def with_nested(item):
    yield item
    for value in vars(item).values():
        for child in value if isinstance(value, list) else [value]:
            if isinstance(child, OBJECTS):
                yield from with_nested(child)


async def collect(items):
    return [found async for item in items for found in with_nested(item)]


@pytest.mark.parametrize("name", ENDPOINTS)
def test_each_instance_has_its_own_endpoint_class(name):
    first, second = TikTokApi(), TikTokApi()

    assert getattr(first, name).parent is first
    assert getattr(second, name).parent is second
    assert issubclass(getattr(first, name), ENDPOINTS[name])
    assert getattr(TikTokApi, name) is ENDPOINTS[name]
    for attribute in ("__name__", "__qualname__", "__module__", "__doc__"):
        assert getattr(getattr(first, name), attribute) == getattr(
            ENDPOINTS[name], attribute
        )
    assert ENDPOINTS[name].parent is second


@pytest.mark.asyncio
@pytest.mark.parametrize("name", LISTINGS)
async def test_results_and_nested_objects_use_their_own_instance(name):
    first, second = fake_api(), fake_api()

    found = await collect(LISTINGS[name](first))

    assert found
    assert all(item.parent is first for item in found)
    assert first.requests
    assert not second.requests


@pytest.mark.asyncio
async def test_instances_running_at_the_same_time_stay_separate():
    apis = [fake_api(), fake_api()]
    jobs = [(api, listing) for listing in LISTINGS.values() for api in apis]

    results = await asyncio.gather(*(collect(listing(api)) for api, listing in jobs))

    for (api, _), found in zip(jobs, results, strict=True):
        assert found
        assert all(item.parent is api for item in found)
    assert apis[0].requests == apis[1].requests


@pytest.mark.asyncio
async def test_an_item_search_uses_its_own_instance():
    first, _ = TikTokApi(), TikTokApi()

    async def make_request(**kwargs):
        return {"item_list": [VIDEO]}

    first.make_request = make_request

    found = await collect(first.search.search_type("x", "item", count=1))

    assert len(found) == 4
    assert all(item.parent is first for item in found)


def test_nested_objects_keep_their_types():
    first, _ = TikTokApi(), TikTokApi()
    video = first.video(data=VIDEO)

    nested = [video, video.author, video.sound, *video.hashtags]

    assert [type(item).__name__ for item in nested] == [
        "Video",
        "User",
        "Sound",
        "Hashtag",
    ]
    for item, cls in zip(nested, (Video, User, Sound, Hashtag), strict=True):
        assert isinstance(item, cls)
        assert item.parent is first


@pytest.mark.asyncio
async def test_video_url_and_bytes_use_their_own_sessions(monkeypatch):
    first, second = TikTokApi(), TikTokApi()
    used = []

    class Stop(Exception):
        pass

    def get_session(api):
        def record(**kwargs):
            used.append(api)
            raise Stop

        return record

    for api in (first, second):
        monkeypatch.setattr(api, "_get_session", get_session(api))

    with pytest.raises(Stop):
        first.video(url="https://www.tiktok.com/@u/video/1")
    video = first.video(data=VIDEO)
    with pytest.raises(Stop):
        await video.info()
    with pytest.raises(Stop):
        await video.bytes()

    assert used == [first, first, first]


@pytest.mark.parametrize(
    "create",
    [
        lambda api: api.user(data={"id": None, "secUid": "s", "uniqueId": "u"}),
        lambda api: api.hashtag(data={}),
        lambda api: api.sound(data={}),
        lambda api: api.playlist(data={"id": "1", "creator": VIDEO["author"]}),
        lambda api: api.video(data={**VIDEO, "id": None}),
    ],
    ids=["user", "hashtag", "sound", "playlist", "video"],
)
def test_incomplete_data_is_logged_by_its_own_instance(create, caplog):
    first = TikTokApi(logger_name="first")
    TikTokApi(logger_name="second")

    with caplog.at_level(logging.ERROR):
        try:
            create(first)
        except TypeError as error:
            assert str(error) == "You must provide id or url parameter."

    errors = [record for record in caplog.records if record.levelno == logging.ERROR]
    assert {record.name for record in errors} == {"first"}


class MyVideo(Video):
    pass


class ReducedVideo(Video):
    def __reduce__(self):
        return type(self), (self.id,)


class ReducedExVideo(Video):
    def __reduce_ex__(self, protocol):
        return type(self), (self.id,)


class AbstractVideo(Video, abc.ABC):
    pass


class PluginVideo(Video):
    subclasses = 0

    def __init_subclass__(cls, plugin, **kwargs):
        PluginVideo.subclasses += 1
        super().__init_subclass__(**kwargs)


class Outer:
    class NestedVideo(Video):
        pass


class HookedVideo(PluginVideo, plugin="x"):
    pass


CUSTOM = [Video, MyVideo, ReducedVideo, ReducedExVideo, AbstractVideo, HookedVideo]


class MyApi(TikTokApi):
    def __getstate__(self):
        return {**self.__dict__, "sessions": []}


class SetsVideoFirst(TikTokApi):
    def __init__(self):
        self.video = MyVideo
        super().__init__()


def test_a_class_set_before_init_is_kept():
    first, _ = SetsVideoFirst(), SetsVideoFirst()

    assert isinstance(first.video(id="1"), MyVideo)
    assert first.video(id="1").parent is first


class PublicVideo(Video):
    def _public(self):
        return "public"


class PublicChildVideo(PublicVideo):
    pass


@pytest.mark.parametrize("cls", [PublicVideo, PublicChildVideo])
def test_a_class_with_its_own_public_method_is_kept(cls):
    api = type("MyApi", (TikTokApi,), {"video": cls})()
    TikTokApi()
    video = api.video(id="1")

    assert video.parent is api
    assert video._public() == "public"


def test_a_nested_class_keeps_its_name():
    api = type("MyApi", (TikTokApi,), {"video": Outer.NestedVideo})()

    assert api.video.__qualname__ == "Outer.NestedVideo"


def test_binding_a_class_does_not_run_its_subclass_hook():
    type("HookedApi", (TikTokApi,), {"video": HookedVideo})()

    assert PluginVideo.subclasses == 1


def test_replacing_the_name_in_the_module_is_harmless(monkeypatch):
    monkeypatch.setattr("TikTokApi.tiktok.User", mock.Mock())

    assert isinstance(TikTokApi().user(username="x"), User)


def test_an_overridden_endpoint_class_is_kept():
    class MyApi(TikTokApi):
        video = MyVideo

    first, _ = MyApi(), MyApi()
    video = first.video(data=VIDEO)

    assert isinstance(video, MyVideo)
    assert video.parent is first
    assert type(pickle.loads(pickle.dumps(video))) is MyVideo


def test_an_endpoint_replaced_by_something_else_is_kept():
    class MyApi(TikTokApi):
        user = staticmethod(functools.partial(User, username="fixed"))

        def video(self, id):
            return self, id

        @property
        def sound(self):
            return self.set_after_init

    api = MyApi()

    assert api.user().username == "fixed"
    assert api.video("1") == (api, "1")
    with pytest.raises(AttributeError):
        _ = api.sound


@pytest.mark.parametrize("copier", [copy.copy, copy.deepcopy])
@pytest.mark.parametrize("cls", CUSTOM)
def test_a_copy_keeps_its_instance(copier, cls):
    first = type("MyApi", (TikTokApi,), {"video": cls})()
    TikTokApi()
    video = first.video(id="1")

    copied = copier(video)

    assert copied is not video
    assert vars(copied) == vars(video)
    assert copied.parent is first


def test_a_deep_copy_keeps_the_instance_of_nested_objects():
    first, _ = TikTokApi(), TikTokApi()
    video = first.video(data=VIDEO)

    copied = copy.deepcopy(video)

    assert copied.author is not video.author
    assert copied.as_dict is not video.as_dict
    assert all(item.parent is first for item in with_nested(copied))


@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
@pytest.mark.parametrize("cls", CUSTOM)
def test_a_pickle_holds_the_public_class_and_no_instance(cls, protocol):
    api = type("MyApi", (TikTokApi,), {"video": cls})()
    api.unpicklable = lambda: None
    video = api.video(id="1")

    loaded = pickle.loads(pickle.dumps(video, protocol))

    assert type(loaded) is cls
    assert vars(loaded) == vars(video)


@pytest.mark.parametrize("cls", CUSTOM)
def test_a_pickler_that_saves_unknown_classes_by_value_gets_the_public_class(cls):
    api = type("MyApi", (TikTokApi,), {"video": cls})()
    video = api.video(id="1")
    saved = []

    class CloudPickler(pickle.Pickler):
        def reducer_override(self, obj):
            if isinstance(obj, type):
                saved.append(obj)
            return NotImplemented

    CloudPickler(io.BytesIO(), 5).dump(video)

    assert cls in saved
    assert api.video not in saved


def test_serializers_that_read_protocol_2_see_a_plain_object():
    api = TikTokApi()

    new, args, state, *_ = api.user(username="x").__reduce_ex__(2)

    assert new.__name__ == "__newobj__"
    assert args == (api.user,)
    assert state["username"] == "x"


@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
def test_an_endpoint_class_can_be_pickled(protocol):
    api = TikTokApi()

    for name, cls in ENDPOINTS.items():
        assert pickle.loads(pickle.dumps(getattr(api, name), protocol)) is cls


class FromBound(TikTokApi().video):
    pass


def test_a_class_made_from_an_endpoint_class_can_be_pickled():
    loaded = pickle.loads(pickle.dumps(FromBound(id="1")))

    assert type(loaded) is FromBound


def test_a_class_made_from_an_endpoint_class_can_be_an_endpoint():
    first = type("MyApi", (TikTokApi,), {"video": FromBound})()
    TikTokApi()

    for api in (first, copy.copy(first), copy.deepcopy(first)):
        video = api.video(id="1")
        assert isinstance(video, FromBound)
        assert video.parent is api
        assert type(pickle.loads(pickle.dumps(video))) is FromBound


class NamedVideo(Video):
    def __reduce__(self):
        return "NAMED_VIDEO"


NAMED_VIDEO = type("MyApi", (TikTokApi,), {"video": NamedVideo})().video(id="1")


def test_an_object_pickled_by_name_stays_the_same_object():
    assert copy.copy(NAMED_VIDEO) is NAMED_VIDEO
    assert pickle.loads(pickle.dumps(NAMED_VIDEO)) is NAMED_VIDEO


def test_more_instances_do_not_grow_the_pickle_registry():
    TikTokApi()
    before = len(copyreg.dispatch_table)

    TikTokApi()

    assert len(copyreg.dispatch_table) == before


def test_an_api_with_a_state_tuple_can_be_copied():
    class TupleStateApi(TikTokApi):
        def __getstate__(self):
            return self.__dict__.copy(), None

    copied = copy.copy(TupleStateApi())

    assert copied.user(username="x").parent is copied


def test_an_api_with_slots_can_be_copied():
    class SlotsApi(TikTokApi):
        __slots__ = ("extra",)

    first = SlotsApi()
    first.extra = "x"

    copied = copy.copy(first)

    assert copied.extra == "x"
    assert copied.user(username="x").parent is copied


@dataclasses.dataclass
class FakeUser:
    username: str


def test_an_endpoint_patched_on_the_class_is_used_unchanged(monkeypatch):
    monkeypatch.setattr(TikTokApi, "user", FakeUser)

    assert TikTokApi().user is FakeUser


@pytest.mark.parametrize("patched", [MyVideo, mock.Mock()], ids=["class", "mock"])
def test_an_overridden_endpoint_is_kept_when_the_class_is_patched(monkeypatch, patched):
    monkeypatch.setattr(TikTokApi, "video", patched)
    cls = type("MyApi", (TikTokApi,), {"video": ReducedVideo})

    first, _ = cls(), cls()

    assert isinstance(first.video(id="1"), ReducedVideo)
    assert first.video(id="1").parent is first


def test_the_raw_attributes_do_not_include_the_instance():
    user = TikTokApi().user(username="x")

    assert vars(user) == {"username": "x", "user_id": None, "sec_uid": None}


@pytest.mark.parametrize(
    "copier",
    [copy.copy, copy.deepcopy, lambda api: pickle.loads(pickle.dumps(api))],
    ids=["copy", "deepcopy", "pickle"],
)
@pytest.mark.parametrize("cls", [TikTokApi, MyApi])
def test_a_copied_api_uses_itself(copier, cls):
    first = cls()
    first.__init__()

    copied = copier(first)

    assert copied.video(data=VIDEO).author.parent is copied
    assert first.video(data=VIDEO).author.parent is first
    assert copied.user.__mro__[2:] == User.__mro__
    assert type(pickle.loads(pickle.dumps(copied.video(id="1")))) is Video


@pytest.mark.parametrize(
    "create",
    [
        "api = TikTokApi()",
        "api = TikTokApi(); video = api.video(id='1')",
        "(lambda: setattr(TikTokApi(), 'sessions', [1]))(); api = TikTokApi()",
    ],
)
def test_an_instance_left_open_is_reported_at_exit(create):
    script = f"from TikTokApi import TikTokApi; {create}; api.sessions = [1, 2]"

    run = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)

    assert run.returncode == 0
    assert "Leaked resources: 2 sessions" in run.stderr
