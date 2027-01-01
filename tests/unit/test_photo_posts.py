from __future__ import annotations

import copy
import json
import pickle
from types import SimpleNamespace

import pytest
import requests

from TikTokApi import TikTokApi
from TikTokApi.api.video import Video

POST_ID = "7723729562621725966"
PHOTO_LINK = f"https://www.tiktok.com/@user/photo/{POST_ID}"
VIDEO_LINK = f"https://www.tiktok.com/@user/video/{POST_ID}"
SHORT_LINK = "https://vm.tiktok.com/abc/"


def image(number):
    return {
        "imageURL": {
            "urlList": [f"https://cdn/{number}.jpg", f"https://backup/{number}.jpg"]
        },
        "imageWidth": 1080,
        "imageHeight": 1920,
    }


IMAGE_URLS = ["https://cdn/2.jpg", "https://cdn/1.jpg", "https://cdn/3.jpg"]
POST = {
    "id": POST_ID,
    "createTime": 1700000000,
    "author": "user",
    "imagePost": {"images": [image(2), image(1), image(3)], "cover": image(9)},
    "video": {"downloadAddr": "", "playAddr": ""},
}


@pytest.fixture
def tiktok(monkeypatch):
    requested = []

    def follow(url):
        return url.replace(SHORT_LINK, f"{PHOTO_LINK}?_r=1")

    def get(url, **kwargs):
        requested.append(url)
        scope = {}
        if "/video/" in url:
            scope["webapp.video-detail"] = {"itemInfo": {"itemStruct": POST}}
        data = json.dumps({"__DEFAULT_SCOPE__": scope})
        return SimpleNamespace(
            url=follow(url),
            status_code=200,
            cookies=[],
            text=f'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">{data}</script>',
        )

    monkeypatch.setattr(
        requests, "head", lambda url, **kwargs: SimpleNamespace(url=follow(url))
    )
    monkeypatch.setattr(requests, "get", get)
    return requested


@pytest.fixture
def api():
    api = TikTokApi()
    api._get_session = lambda **kwargs: (0, SimpleNamespace(headers={}, proxy=None))

    async def set_session_cookies(session, cookies):
        pass

    api.set_session_cookies = set_session_cookies
    return api


@pytest.mark.asyncio
@pytest.mark.parametrize("use_from_url", [False, True])
@pytest.mark.parametrize(
    "link, pages",
    [
        (PHOTO_LINK, [VIDEO_LINK]),
        (f"{PHOTO_LINK}?lang=en", [f"{VIDEO_LINK}?lang=en"]),
        (f"{PHOTO_LINK}?from=/video/1", [f"{VIDEO_LINK}?from=/video/1"]),
        (VIDEO_LINK, [VIDEO_LINK]),
        (SHORT_LINK, [SHORT_LINK, f"{VIDEO_LINK}?_r=1"]),
    ],
)
async def test_info_reads_a_photo_post_from_its_video_page(
    api, tiktok, link, pages, use_from_url
):
    video = await api.video.from_url(link) if use_from_url else api.video(url=link)

    assert (video.id, video.url, video.image_urls) == (POST_ID, link, [])
    assert await video.info() == POST
    assert tiktok == pages
    assert video.image_urls == IMAGE_URLS
    assert video.url == link


@pytest.mark.asyncio
async def test_a_video_link_that_mentions_a_photo_is_requested_unchanged(api, tiktok):
    link = f"{VIDEO_LINK}?from=/photo/1"
    video = api.video(url=link)
    await video.info()

    assert video.id == POST_ID
    assert tiktok == [link]


def test_a_profile_link_that_mentions_a_photo_is_still_refused(api, tiktok):
    with pytest.raises(TypeError, match="URL format not supported"):
        api.video(url="https://www.tiktok.com/@user?next=/photo/1")


def test_image_urls_follow_as_dict():
    video = TikTokApi().video(data=POST)
    video.as_dict = {**POST, "imagePost": {"images": [image(5)]}}

    assert video.image_urls == ["https://cdn/5.jpg"]


@pytest.mark.parametrize(
    "post",
    [
        None,
        "text",
        [],
        {},
        {"images": None},
        {"images": 1},
        {"images": "text"},
        {"images": {"imageURL": {}}},
        {"images": [None, "text", 1, [], {}]},
        {"images": [{"imageURL": None}, {"imageURL": "https://cdn/1.jpg"}]},
        {"images": [{"imageURL": {"urlList": urls}} for urls in (None, [], [None])]},
        {"images": [{"imageURL": {"urlList": urls}} for urls in ("https://a", {}, 1)]},
    ],
)
def test_unexpected_data_gives_no_image_urls(post):
    assert TikTokApi().video(data={**POST, "imagePost": post}).image_urls == []


def test_a_normal_video_has_no_image_urls():
    data = {key: value for key, value in POST.items() if key != "imagePost"}

    assert TikTokApi().video(data=data).image_urls == []
    assert TikTokApi().video(id=POST_ID).image_urls == []


def test_one_bad_image_does_not_lose_the_others():
    post = {"images": [image(1), {"imageURL": {}}, image(2)]}
    video = TikTokApi().video(data={**POST, "imagePost": post})

    assert video.image_urls == ["https://cdn/1.jpg", "https://cdn/2.jpg"]


class WithProperty(Video):
    @property
    def image_urls(self):
        return ["mine"]


class WithClassAttribute(Video):
    image_urls = ["mine"]


class WithInstanceAttribute(Video):
    def __init__(self, *args, **kwargs):
        self.image_urls = ["mine"]
        super().__init__(*args, **kwargs)


class WithLookup(Video):
    def __getattr__(self, name):
        if name == "image_urls":
            return ["mine"]
        raise AttributeError(name)


@pytest.mark.parametrize(
    "video_class", [WithProperty, WithClassAttribute, WithInstanceAttribute, WithLookup]
)
def test_a_script_can_use_the_name_image_urls_for_itself(monkeypatch, video_class):
    monkeypatch.setattr(TikTokApi, "video", video_class)

    assert TikTokApi().video(data=POST).image_urls == ["mine"]


@pytest.mark.parametrize("unusable", [None, "", 1, {}])
def test_an_image_without_a_usable_first_link_uses_the_next(unusable):
    links = [unusable, "https://backup/1.jpg", "https://other/1.jpg"]
    post = {"images": [{"imageURL": {"urlList": links}}, image(2)]}
    video = TikTokApi().video(data={**POST, "imagePost": post})

    assert video.image_urls == ["https://backup/1.jpg", "https://cdn/2.jpg"]


def test_an_error_in_a_scripts_own_image_urls_is_not_hidden(monkeypatch):
    class WithBrokenProperty(Video):
        @property
        def image_urls(self):
            return self.missing

    monkeypatch.setattr(TikTokApi, "video", WithBrokenProperty)

    with pytest.raises(AttributeError, match="missing"):
        _ = TikTokApi().video(data=POST).image_urls


def test_image_urls_are_not_stored():
    video = TikTokApi().video(data=POST)
    before = set(vars(video))

    assert video.image_urls == IMAGE_URLS
    assert set(vars(video)) == before


@pytest.mark.parametrize(
    "copier", [copy.copy, copy.deepcopy, lambda item: pickle.loads(pickle.dumps(item))]
)
def test_a_copy_keeps_its_image_urls(copier):
    assert copier(TikTokApi().video(data=POST)).image_urls == IMAGE_URLS
