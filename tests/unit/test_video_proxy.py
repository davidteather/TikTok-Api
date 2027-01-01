from __future__ import annotations

import asyncio
import base64
import json
import logging
import subprocess
import sys
import threading
import time
import traceback
from types import SimpleNamespace

import httpx
import pytest
import requests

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
        if first == b"\x04":
            await reader.readexactly(7)
            await reader.readuntil(b"\x00")
            writer.write(b"\x00\x5a" + bytes(6))
            first = b""
        elif first == b"\x05":
            methods = await reader.readexactly((await reader.readexactly(1))[0])
            writer.write(b"\x05" + methods[-1:])
            if methods[-1:] == b"\x02":
                user = (await reader.readexactly(2))[1]
                password = (await reader.readexactly(user + 1))[-1]
                await reader.readexactly(password)
                writer.write(b"\x01\x00")
            host = (await reader.readexactly(5))[4]
            await reader.readexactly(host + 2)
            writer.write(b"\x05\x00\x00\x01" + bytes(6))
            first = b""
        request = (first + await reader.readuntil(b"\r\n\r\n")).decode()
        self.requests.append(request)
        while not self.release.is_set():
            await asyncio.sleep(0.01)
        status = b"200 OK"
        if "/short" in request.split("\r\n")[0]:
            status = b"302 Found\r\nLocation: " + URL.encode()
        body = b"" if request.startswith("HEAD") else PAGE
        writer.write(
            b"HTTP/1.1 %s\r\nSet-Cookie: a=b\r\nContent-Length: %d\r\n"
            b"Connection: close\r\n\r\n" % (status, len(PAGE)) + body
        )
        await writer.drain()
        writer.close()

    def close(self):
        self.release.set()
        self.loop.call_soon_threadsafe(self.server.close)
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join()
        self.loop.close()


@pytest.fixture
def proxy(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "*")
    local = LocalProxy()
    yield local
    local.close()


def make_api(session_proxy):
    async def get_cookies(session):
        return {"tt_chain_token": "abc"}

    async def set_cookies(session, cookies):
        assert [cookie["name"] for cookie in cookies] == ["a"]

    api = TikTokApi()
    api._cleanup_called = True
    api.sessions = [
        SimpleNamespace(headers={"x-a": "b"}, proxy=session_proxy, is_valid=True)
    ]
    api.get_session_cookies = get_cookies
    api.set_session_cookies = set_cookies
    return api


async def run(api, call, url=URL, **kwargs):
    if call == "url":
        return api.video(url=url, **kwargs).id
    video = api.video(id="1")
    video.url = url
    video.as_dict = {"video": {"downloadAddr": url}}
    if call == "info":
        return await video.info(**kwargs)
    if call == "bytes":
        return await video.bytes(**kwargs)
    return b"".join([chunk async for chunk in await video.bytes(stream=True, **kwargs)])


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize("server", ["http://{}", "{}", "http://{}\n"])
async def test_video_requests_use_the_session_proxy_and_login(proxy, call, server):
    api = make_api({"server": server.format(proxy.address), **LOGIN})

    result = await run(api, call)

    assert result == {"url": "1", "info": VIDEO}.get(call, PAGE)
    [request] = proxy.requests
    assert request.split(" ")[1] == URL
    assert "x-a: b" in request
    assert ("cookie: tt_chain_token=abc" in request.lower()) == (
        call in ("bytes", "stream")
    )
    login = base64.b64encode(b"made-up-user:made-up:p@ss/word").decode()
    assert f"proxy-authorization: basic {login}".lower() in request.lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_a_proxy_login_can_have_any_characters(proxy, call):
    login = {"username": "us\u00e9r", "password": "\u043f@:/%41"}

    await run(make_api({"server": f"http://{proxy.address}", **login}), call)

    [request] = proxy.requests
    sent = base64.b64encode("us\u00e9r:\u043f@:/%41".encode()).decode()
    assert f"proxy-authorization: basic {sent}".lower() in request.lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_video_requests_work_with_a_proxy_that_has_no_login(proxy, call):
    await run(make_api({"server": f"http://{proxy.address}"}), call)

    [request] = proxy.requests
    assert "proxy-authorization" not in request.lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize(
    "make_proxy", [str, lambda url: {"http": url}, lambda url: {"server": url}]
)
async def test_a_proxy_passed_to_the_call_replaces_the_session_proxy(
    proxy, call, make_proxy
):
    api = make_api({"server": "http://127.0.0.1:9"})

    await run(api, call, proxy=make_proxy(f"http://made-up:p%40ss@{proxy.address}"))

    [request] = proxy.requests
    login = base64.b64encode(b"made-up:p@ss").decode()
    assert f"proxy-authorization: basic {login}".lower() in request.lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_redirects_stay_on_the_session_proxy(proxy, call):
    api = make_api({"server": f"http://{proxy.address}"})

    result = await run(api, call, url="http://vm.tiktok.invalid/short")

    assert result == {"url": "1", "info": VIDEO}.get(call, PAGE)
    assert len(proxy.requests) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_environment_proxies_work_without_a_session_proxy(
    proxy, call, monkeypatch
):
    monkeypatch.delenv("http_proxy", raising=False)
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.setenv("HTTP_PROXY", f"http://{proxy.address}")
    monkeypatch.setenv("ALL_PROXY", "socks://127.0.0.1:9")
    monkeypatch.setenv("NO_PROXY", "localhost,fd00::/8")

    await run(make_api(None), call)

    assert len(proxy.requests) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_an_empty_proxy_skips_the_session_proxy(proxy, call):
    api = make_api({"server": f"http://{proxy.address}"})

    with pytest.raises(Exception):  # noqa: B017
        await run(api, call, url="http://127.0.0.1:9/@me/video/1", proxy={})

    assert proxy.requests == []


@pytest.mark.asyncio
@pytest.mark.parametrize("call", ["info", "bytes", "stream"])
async def test_other_tasks_run_while_a_video_request_waits(proxy, call):
    proxy.release.clear()
    too_late = threading.Timer(5, proxy.release.set)
    too_late.start()
    task = asyncio.create_task(
        run(make_api({"server": f"http://{proxy.address}"}), call)
    )

    async def answer():
        while not proxy.requests:
            await asyncio.sleep(0.01)
        too_late.cancel()
        assert not proxy.release.is_set()
        proxy.release.set()

    await asyncio.wait_for(answer(), 10)
    await task


@pytest.mark.asyncio
async def test_requests_in_a_thread_run_one_at_a_time_and_in_order(monkeypatch):
    running = []
    done = []

    def get(url, **kwargs):
        running.append(url)
        assert running == [url]
        time.sleep(0.05 if url == "0" else 0)
        running.remove(url)
        done.append(url)
        return SimpleNamespace(content=b"")

    monkeypatch.setattr(requests, "get", get)
    api = make_api(None)

    await asyncio.gather(*(run(api, "bytes", url=str(i)) for i in range(5)))

    assert done == ["0", "1", "2", "3", "4"]


@pytest.mark.asyncio
@pytest.mark.parametrize("call", ["info", "bytes"])
async def test_a_stuck_request_can_be_cancelled(proxy, call):
    proxy.release.clear()
    too_late = threading.Timer(5, proxy.release.set)
    too_late.start()
    api = make_api({"server": f"http://{proxy.address}"})

    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(run(api, call), 0.3)

    assert not proxy.release.is_set()
    too_late.cancel()
    proxy.release.set()
    assert await run(api, call) in (VIDEO, PAGE)


def test_a_stuck_request_does_not_keep_python_running(proxy):
    proxy.release.clear()
    script = f"""
import asyncio
from tests.unit.test_video_proxy import make_api, run

work = run(make_api({{"server": "http://{proxy.address}"}}), "info")
try:
    asyncio.run(asyncio.wait_for(work, 0.3))
except asyncio.TimeoutError:
    print("stopped")
"""
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, timeout=30
    )

    assert result.stdout.strip() == "stopped", result.stderr


def test_video_requests_work_after_the_main_thread_finished(proxy):
    script = f"""
import asyncio, threading, time
from tests.unit.test_video_proxy import make_api, run

def work():
    time.sleep(0.5)
    url = "http://localhost:{proxy.address.split(":")[1]}/@me/video/1"
    print(asyncio.run(run(make_api(None), "info", url=url)))

threading.Thread(target=work).start()
"""
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, timeout=30
    )

    assert result.stdout.strip() == str(VIDEO), result.stderr


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "url, session_proxy, error, stream_error",
    [
        (
            "http://127.0.0.1:9/",
            None,
            requests.exceptions.ConnectionError,
            httpx.ConnectError,
        ),
        (
            URL,
            {"server": "http://127.0.0.1:9"},
            requests.exceptions.ProxyError,
            httpx.ConnectError,
        ),
        (
            "tiktok.invalid",
            None,
            requests.exceptions.MissingSchema,
            ValueError,
        ),
    ],
)
@pytest.mark.parametrize("call", CALLS)
async def test_network_errors_keep_their_types(
    call, url, session_proxy, error, stream_error
):
    with pytest.raises(stream_error if call == "stream" else error):
        await run(make_api(session_proxy), call, url=url)


@pytest.mark.asyncio
@pytest.mark.parametrize("call", ["url", "info", "bytes"])
@pytest.mark.parametrize("name", ["REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"])
async def test_certificates_from_the_environment_are_used(monkeypatch, call, name):
    monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
    monkeypatch.setenv(name, "/missing/certificates.pem")

    with pytest.raises(OSError, match=r"missing/certificates\.pem"):
        await run(make_api(None), call, url="https://127.0.0.1:9/")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "ignores, kwargs, verify",
    [(False, {}, True), (True, {}, False), (True, {"proxy": {}}, True)],
)
@pytest.mark.parametrize("call", CALLS)
async def test_ignored_https_errors_and_time_limits(
    monkeypatch, call, ignores, kwargs, verify
):
    sent = []

    def send(adapter, request, **options):
        sent.append((options["verify"], options["timeout"]))
        raise requests.exceptions.ConnectionError

    def transport(**options):
        sent.append((options["verify"], 30))
        raise httpx.ConnectError("")

    monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
    monkeypatch.delenv("CURL_CA_BUNDLE", raising=False)
    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
    monkeypatch.setattr(httpx, "AsyncHTTPTransport", transport)
    api = make_api({"server": "http://127.0.0.1:9"})
    api.sessions[0]._verify = not ignores

    with pytest.raises((requests.exceptions.ConnectionError, httpx.ConnectError)):
        await run(api, call, **kwargs)

    assert sent == [(verify, {"url": 10, "stream": 30}.get(call))]


@pytest.mark.asyncio
async def test_a_silent_stream_times_out(monkeypatch):
    timeouts = []

    async def handle(transport, request):
        timeouts.append(request.extensions["timeout"]["read"])
        raise httpx.ReadTimeout("no answer")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", handle)

    with pytest.raises(httpx.ReadTimeout):
        await run(make_api(None), "stream")

    assert timeouts == [30]


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize(
    "session_proxy",
    [
        {"server": "http://127.0.0.1:9", **LOGIN},
        {"server": "bad://made-up-host:1", **LOGIN},
        {"http": "127.0.0.1:9:made-up-user:made-up-password"},
        {"http": "http://made-up-user:made-up pass#word@127.0.0.1:9"},
    ],
)
async def test_proxy_errors_and_logs_hide_the_login(caplog, call, session_proxy):
    caplog.set_level(logging.DEBUG)

    with pytest.raises(Exception) as error:  # noqa: B017
        await run(make_api(session_proxy), call)

    shown = "".join(traceback.format_exception(None, error.value, None))
    assert "made-up" not in f"{shown} {error.value!r} {caplog.text}"


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize("scheme", ["http://", ""])
async def test_proxy_errors_hide_the_proxy_address(call, scheme):
    with pytest.raises(Exception) as error:  # noqa: B017
        await run(make_api({"server": f"{scheme}made-up-host.invalid:1"}), call)

    shown = "".join(traceback.format_exception(None, error.value, None))
    assert "made-up" not in f"{shown} {error.value!r}"


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize(
    "server", ["socks5://{}", "socks://{}", "socks5://made-up-user:made-up-password@{}"]
)
async def test_a_socks_proxy_is_used(proxy, caplog, call, server):
    caplog.set_level(logging.DEBUG)
    api = make_api({"server": server.format(proxy.address)})

    assert await run(api, call) == {"url": "1", "info": VIDEO}.get(call, PAGE)

    assert len(proxy.requests) == 1
    assert "made-up" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize("scheme, passed", [("socks4", False), ("SOCKS4", True)])
async def test_a_socks4_proxy_is_used(proxy, call, scheme, passed):
    socks4 = {"server": f"{scheme}://{proxy.address}"}
    api = make_api(None if passed else socks4)
    kwargs = {"proxy": socks4} if passed else {}

    result = await run(api, call, url="http://127.0.0.1:9/@me/video/1", **kwargs)

    assert result == {"url": "1", "info": VIDEO}.get(call, PAGE)
    assert len(proxy.requests) == 1
