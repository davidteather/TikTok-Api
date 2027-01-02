from __future__ import annotations

import logging
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import pytest
import requests

from TikTokApi import TikTokApi

MP4 = b"\x00\x00\x00\x20ftypisom" + b"made-up video" * 10
OTHER_MP4 = b"\x00\x00\x00\x20ftypmp42" + b"another video" * 10
DENIED = (403, b"<HTML><HEAD><TITLE>Access Denied</TITLE></HEAD></HTML>")
DOWNLOAD = "https://v16.tiktok.invalid/download?sig=made-up"
PLAY = "https://v16.tiktok.invalid/play?sig=made-up"
BAD_PORT = "https://tiktok.invalid:99999/"
LISTED = [f"https://tiktok.invalid/{name}?sig=made-up" for name in "abc"]


def bitrates(*links):
    return [{"PlayAddr": {"UrlList": list(links)}}]


class Chunks(httpx.AsyncByteStream):
    def __init__(self, body, size, closed):
        self.chunks = [body[i : i + size] for i in range(0, len(body), size)]
        self.closed = closed

    async def __aiter__(self):
        for chunk in self.chunks:
            yield chunk

    async def aclose(self):
        self.closed.append(self)


class FakeTikTok:
    def __init__(self):
        self.answers = {}
        self.requests = []
        self.chunk_size = 50
        self.closed = []

    def answer(self, url, headers, timeout):
        self.requests.append(
            SimpleNamespace(url=url, headers=dict(headers), timeout=timeout)
        )
        answer = self.answers.get(url, DENIED)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def send(self, adapter, request, timeout=None, **options):
        answer = self.answer(request.url, request.headers, timeout)
        if answer is None:
            raise requests.exceptions.ConnectionError("no")
        response = requests.Response()
        response.status_code, response._content = answer
        response.url, response.request = request.url, request
        return response

    async def send_stream(self, transport, request):
        timeout = request.extensions["timeout"]
        answer = self.answer(str(request.url), request.headers, timeout)
        if answer is None:
            raise httpx.ConnectError("no")
        status, body = answer
        return httpx.Response(status, stream=Chunks(body, self.chunk_size, self.closed))

    @property
    def urls(self):
        return [request.url for request in self.requests]


@pytest.fixture
def tiktok(monkeypatch):
    fake = FakeTikTok()
    monkeypatch.setattr(
        requests.adapters.HTTPAdapter,
        "send",
        lambda *args, **options: fake.send(*args, **options),
    )
    monkeypatch.setattr(
        httpx.AsyncHTTPTransport,
        "handle_async_request",
        lambda *args: fake.send_stream(*args),
    )
    return fake


def make_video(**data):
    async def get_cookies(session):
        return {"tt_chain_token": "abc"}

    api = TikTokApi()
    session = SimpleNamespace(headers={"x-a": "b"}, proxy=None)
    api._get_session = lambda **kwargs: (0, session)
    api.get_session_cookies = get_cookies
    video = api.video(id="1")
    video.as_dict = {"video": data}
    return video


async def download(video, stream):
    if stream:
        return b"".join([chunk async for chunk in await video.bytes(stream=True)])
    return await video.bytes()


both = pytest.mark.parametrize("stream", [False, True])


@pytest.mark.asyncio
@both
async def test_only_the_first_address_is_asked_when_it_has_the_video(
    tiktok, caplog, stream
):
    tiktok.answers = {DOWNLOAD: (206, MP4), PLAY: (206, OTHER_MP4)}
    video = make_video(
        downloadAddr=DOWNLOAD, playAddr=PLAY, bitrateInfo=bitrates(*LISTED)
    )

    assert await download(video, stream) == MP4
    assert tiktok.urls == [DOWNLOAD]
    assert caplog.text == ""


@pytest.mark.asyncio
@both
@pytest.mark.parametrize(
    "refusal",
    [
        DENIED,
        (403, b""),
        (403, b"\n<?xml version"),
        (200, b"<html>"),
        (200, b'{"a": 1}'),
    ],
)
async def test_a_refused_address_is_followed_by_the_next(
    tiktok, caplog, stream, refusal
):
    tiktok.answers = {DOWNLOAD: refusal, PLAY: (206, MP4), LISTED[2]: (206, OTHER_MP4)}
    video = make_video(
        downloadAddr=DOWNLOAD, playAddr=PLAY, bitrateInfo=bitrates(*LISTED)
    )

    assert await download(video, stream) == MP4
    assert tiktok.urls == [DOWNLOAD, PLAY]
    assert caplog.text == ""


@pytest.mark.asyncio
@both
@pytest.mark.parametrize("listed_first", [False, True])
async def test_another_link_to_the_same_file_goes_before_other_qualities(
    tiktok, stream, listed_first
):
    same_file = bitrates(PLAY, "https://v19.tiktok.invalid/", "https://tiktok.invalid/")
    other_file = bitrates(*LISTED)
    qualities = same_file + other_file if listed_first else other_file + same_file
    video = make_video(downloadAddr=DOWNLOAD, playAddr=PLAY, bitrateInfo=qualities)
    tiktok.answers = {LISTED[2]: (206, OTHER_MP4)}

    assert await download(video, stream) == OTHER_MP4
    assert tiktok.urls == [
        DOWNLOAD,
        PLAY,
        "https://tiktok.invalid/",
        "https://v19.tiktok.invalid/",
        LISTED[2],
    ]


@pytest.mark.asyncio
@both
@pytest.mark.parametrize("first", [DENIED, (403, b"")])
async def test_when_every_address_is_refused_the_first_answer_is_returned(
    tiktok, caplog, stream, first
):
    tiktok.answers = {DOWNLOAD: first, PLAY: (404, b"other"), LISTED[0]: None}
    video = make_video(
        downloadAddr=DOWNLOAD, playAddr=PLAY, bitrateInfo=bitrates(*LISTED)
    )

    assert await download(video, stream) == first[1]
    assert tiktok.urls == [DOWNLOAD, PLAY, *LISTED[::-1]]
    [record] = caplog.records
    assert record.levelno == logging.ERROR
    assert "no video from any address of TikTokApi.video(id='1')" in caplog.text
    assert "made-up" not in caplog.text


@pytest.mark.asyncio
@both
@pytest.mark.parametrize(
    "data, asked",
    [
        ({"downloadAddr": "", "playAddr": PLAY}, [PLAY]),
        ({"playAddr": PLAY, "bitrateInfo": bitrates(PLAY)}, [PLAY]),
        ({"downloadAddr": DOWNLOAD, "playAddr": ""}, [DOWNLOAD]),
        ({"downloadAddr": DOWNLOAD, "playAddr": DOWNLOAD}, [DOWNLOAD]),
        (
            {
                "downloadAddr": DOWNLOAD,
                "playAddr": PLAY,
                "bitrateInfo": bitrates(LISTED[0], PLAY, LISTED[0], DOWNLOAD),
            },
            [DOWNLOAD, PLAY, LISTED[0]],
        ),
        (
            {
                "downloadAddr": DOWNLOAD,
                "bitrateInfo": bitrates(
                    *(f"https://tiktok.invalid/{number}" for number in range(9))
                ),
            },
            [DOWNLOAD, *(f"https://tiktok.invalid/{number}" for number in "8765")],
        ),
    ],
)
async def test_each_address_is_asked_once_and_at_most_five(tiktok, stream, data, asked):
    assert await download(make_video(**data), stream) == DENIED[1]
    assert tiktok.urls == asked


@pytest.mark.asyncio
@both
@pytest.mark.parametrize(
    "qualities",
    [
        None,
        [],
        {},
        "text",
        5,
        [None],
        [{}],
        [{"PlayAddr": None}],
        [{"PlayAddr": {}}],
        [{"PlayAddr": {"UrlList": None}}],
        [{"PlayAddr": {"UrlList": "text"}}],
        [{"PlayAddr": {"UrlList": [None, 5, "", {}, "//no-scheme"]}}],
    ],
)
async def test_unexpected_bitrate_data_is_skipped(tiktok, stream, qualities):
    video = make_video(downloadAddr=DOWNLOAD, playAddr=PLAY, bitrateInfo=qualities)

    assert await download(video, stream) == DENIED[1]
    assert tiktok.urls == [DOWNLOAD, PLAY]


@pytest.mark.asyncio
@both
async def test_one_bad_quality_does_not_hide_the_others(tiktok, stream):
    qualities = [None, {"PlayAddr": {}}, *bitrates(LISTED[0])]
    video = make_video(downloadAddr=DOWNLOAD, playAddr=PLAY, bitrateInfo=qualities)
    tiktok.answers = {LISTED[0]: (206, MP4)}

    assert await download(video, stream) == MP4


@pytest.mark.asyncio
@both
async def test_a_network_error_at_the_first_address_is_still_raised(tiktok, stream):
    tiktok.answers = {DOWNLOAD: None, PLAY: (206, MP4)}
    video = make_video(downloadAddr=DOWNLOAD, playAddr=PLAY)

    with pytest.raises(
        httpx.ConnectError if stream else requests.exceptions.ConnectionError
    ):
        await download(video, stream)
    assert tiktok.urls == [DOWNLOAD]


@pytest.mark.asyncio
@both
@pytest.mark.parametrize(
    "bad", [PLAY, "https://[bad", "https://a\x00b/", "https://a..b/", BAD_PORT]
)
async def test_an_error_at_a_later_address_is_skipped(tiktok, stream, bad):
    tiktok.answers = {
        PLAY: None,
        BAD_PORT: OverflowError("port must be 0-65535"),
        LISTED[0]: (206, MP4),
    }
    video = make_video(
        downloadAddr=DOWNLOAD, playAddr=bad, bitrateInfo=bitrates(LISTED[0])
    )

    assert await download(video, stream) == MP4


@pytest.mark.asyncio
@both
async def test_later_addresses_get_the_same_headers_and_a_time_limit(tiktok, stream):
    await download(make_video(downloadAddr=DOWNLOAD, playAddr=PLAY), stream)

    first, second = tiktok.requests
    assert first.url != second.url
    assert first.headers == second.headers
    assert {name.lower() for name in first.headers} >= {"x-a", "range", "cookie"}
    if stream:
        assert first.timeout == second.timeout
    else:
        assert (first.timeout, second.timeout) == (None, (30, 60))


@pytest.mark.asyncio
@pytest.mark.parametrize("size", [1, 7, 8, 50])
async def test_a_stream_keeps_the_chunks_as_they_arrive(tiktok, size):
    tiktok.chunk_size = size
    tiktok.answers = {PLAY: (206, MP4)}

    stream = await make_video(playAddr=PLAY).bytes(stream=True)

    chunks = [chunk async for chunk in stream]
    assert chunks == [MP4[i : i + size] for i in range(0, len(MP4), size)]


@pytest.mark.asyncio
@pytest.mark.parametrize("size", [1, 7, 8, 50])
async def test_a_later_address_is_streamed_whole_if_its_chunks_are_small(tiktok, size):
    tiktok.chunk_size = size
    tiktok.answers = {PLAY: (206, MP4)}

    assert await download(make_video(downloadAddr=DOWNLOAD, playAddr=PLAY), True) == MP4


@pytest.mark.asyncio
@both
@pytest.mark.parametrize("file", [b"ID3 made-up music", b"\x1aE\xdf\xa3", b"mp4"])
async def test_a_file_that_is_not_an_mp4_is_returned_as_before(
    tiktok, caplog, stream, file
):
    tiktok.answers = {DOWNLOAD: (200, file), PLAY: (206, MP4)}

    video = make_video(downloadAddr=DOWNLOAD, playAddr=PLAY)

    assert await download(video, stream) == file
    assert tiktok.urls == [DOWNLOAD]
    assert caplog.text == ""


@pytest.mark.asyncio
@pytest.mark.parametrize("content", [None, "<text>", MagicMock()])
async def test_whatever_a_replaced_requests_get_returns_is_passed_on(
    monkeypatch, content
):
    response = SimpleNamespace(content=content)
    monkeypatch.setattr(requests, "get", lambda *args, **options: response)

    assert await make_video(downloadAddr=DOWNLOAD, playAddr=PLAY).bytes() is content


@pytest.mark.asyncio
async def test_a_replaced_httpx_client_can_be_streamed(monkeypatch):
    chunks = MagicMock()
    chunks.__aiter__.return_value = [b"first", b"", b"last"]
    client = MagicMock()
    client.__aenter__.return_value = client
    response = client.stream.return_value.__aenter__.return_value
    response.aiter_bytes = lambda: chunks
    monkeypatch.setattr(httpx, "AsyncClient", lambda **options: client)

    stream = await make_video(downloadAddr=DOWNLOAD, playAddr=PLAY).bytes(stream=True)

    assert [chunk async for chunk in stream] == [b"first", b"", b"last"]


@pytest.mark.asyncio
async def test_a_stream_that_stops_early_closes_every_connection(tiktok):
    tiktok.answers = {PLAY: (206, MP4)}
    chunks = await make_video(downloadAddr=DOWNLOAD, playAddr=PLAY).bytes(stream=True)

    assert MP4.startswith(await anext(chunks))
    await chunks.aclose()

    assert len(tiktok.closed) == 2
