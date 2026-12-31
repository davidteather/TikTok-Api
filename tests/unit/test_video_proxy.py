from __future__ import annotations

import asyncio
import base64
import json
import logging
import threading
from types import SimpleNamespace

import pytest

from TikTokApi import TikTokApi

LOGIN = {"username": "made-up-user", "password": "made-up:p@ss/word"}
VIDEO = {"id": "1", "author": "me"}
PAGE = (
    '<script id="SIGI_STATE" type="application/json">'
    f"{json.dumps({'ItemModule': {'1': VIDEO}})}</script>"
).encode()
URL = "http://tiktok.invalid/@me/video/1"
CALLS = ["url", "info", "bytes", "stream"]


class LocalProxy:
    def __init__(self):
        self.requests: list[str] = []
        self.release = threading.Event()
        self.release.set()
        self.loop = asyncio.new_event_loop()
        self.server = self.loop.run_until_complete(
            asyncio.start_server(self.handle, "127.0.0.1", 0)
        )
        self.address = "127.0.0.1:%d" % self.server.sockets[0].getsockname()[1]
        self.thread = threading.Thread(target=self.loop.run_forever)
        self.thread.start()

    async def handle(self, reader, writer):
        first = await reader.readexactly(1)
        if first == b"\x05":
            await reader.readexactly((await reader.readexactly(1))[0])
            writer.write(b"\x05\x00")
            host = (await reader.readexactly(5))[4]
            await reader.readexactly(host + 2)
            writer.write(b"\x05\x00\x00\x01" + bytes(6))
            first = b""
        request = (first + await reader.readuntil(b"\r\n\r\n")).decode()
        self.requests.append(request)
        while not self.release.is_set():
            await asyncio.sleep(0.01)
        body = b"" if request.startswith("HEAD") else PAGE
        writer.write(
            b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\nConnection: close\r\n\r\n"
            % len(PAGE)
            + body
        )
        await writer.drain()
        writer.close()

    def close(self):
        self.release.set()
        self.server.close()
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join()
        self.loop.close()


@pytest.fixture
def proxy():
    local = LocalProxy()
    yield local
    local.close()


def make_api(session_proxy):
    async def get_cookies(session):
        return {"tt_chain_token": "abc"}

    async def set_cookies(session, cookies):
        pass

    api = TikTokApi()
    api.sessions = [SimpleNamespace(headers={}, proxy=session_proxy, is_valid=True)]
    api.get_session_cookies = get_cookies
    api.set_session_cookies = set_cookies
    return api


async def run(api, call, **kwargs):
    if call == "url":
        return api.video(url=URL, **kwargs).id
    video = api.video(id="1")
    video.url = URL
    video.as_dict = {"video": {"downloadAddr": URL}}
    if call == "info":
        return await video.info(**kwargs)
    if call == "bytes":
        return await video.bytes(**kwargs)
    return b"".join([chunk async for chunk in await video.bytes(stream=True, **kwargs)])


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize("scheme", ["http://", ""])
async def test_video_requests_use_the_session_proxy_and_login(proxy, call, scheme):
    api = make_api({"server": f"{scheme}{proxy.address}", **LOGIN})

    result = await run(api, call)

    assert result == {"url": "1", "info": VIDEO}.get(call, PAGE)
    [request] = proxy.requests
    assert request.split(" ")[1] == URL
    assert ("cookie: tt_chain_token=abc" in request.lower()) == (
        call in ("bytes", "stream")
    )
    login = base64.b64encode(b"made-up-user:made-up:p@ss/word").decode()
    assert f"proxy-authorization: basic {login}".lower() in request.lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_video_requests_work_with_a_proxy_that_has_no_login(proxy, call):
    await run(make_api({"server": f"http://{proxy.address}"}), call)

    [request] = proxy.requests
    assert "proxy-authorization" not in request.lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_a_proxy_passed_to_the_call_replaces_the_session_proxy(proxy, call):
    api = make_api({"server": "http://127.0.0.1:9"})

    await run(api, call, proxy={"http": f"http://made-up:p%40ss@{proxy.address}"})

    [request] = proxy.requests
    login = base64.b64encode(b"made-up:p@ss").decode()
    assert f"proxy-authorization: basic {login}".lower() in request.lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_an_empty_proxy_skips_the_session_proxy(proxy, call):
    api = make_api({"server": f"http://{proxy.address}"})

    with pytest.raises(Exception):  # noqa: B017
        await run(api, call, proxy={})

    assert proxy.requests == []


@pytest.mark.asyncio
@pytest.mark.parametrize("call", ["info", "bytes", "stream"])
async def test_other_tasks_run_while_a_video_request_waits(proxy, call):
    proxy.release.clear()
    task = asyncio.create_task(
        run(make_api({"server": f"http://{proxy.address}"}), call)
    )

    async def answer():
        while not proxy.requests:
            await asyncio.sleep(0.01)
        assert not task.done()
        proxy.release.set()

    await asyncio.wait_for(answer(), 5)
    await task


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize("server", ["http://127.0.0.1:9", "bad://made-up-host:1"])
async def test_proxy_errors_and_logs_hide_the_login(caplog, call, server):
    caplog.set_level(logging.DEBUG)
    api = make_api({"server": server, **LOGIN})

    with pytest.raises(Exception) as error:  # noqa: B017
        await run(api, call)

    assert "made-up" not in f"{error.value} {error.value!r} {caplog.text}"


@pytest.mark.asyncio
async def test_a_socks_proxy_is_used(proxy):
    api = make_api({"server": f"socks5://{proxy.address}"})

    assert await run(api, "info") == VIDEO

    assert len(proxy.requests) == 1
