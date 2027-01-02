from __future__ import annotations

import asyncio
import base64
import json
import logging
import threading
import traceback
import warnings
from collections import UserDict
from concurrent.futures import ThreadPoolExecutor
from types import MappingProxyType, SimpleNamespace
from unittest.mock import MagicMock, Mock

import httpx
import pytest
import requests
from urllib3.exceptions import InsecureRequestWarning

from TikTokApi import TikTokApi

LOGIN = {"username": "made-up-user", "password": "made-up:p@ss/word"}
VIDEO = {"id": "1", "author": "me"}
PAGE = (
    '<script id="SIGI_STATE" type="application/json">'
    f"{json.dumps({'ItemModule': {'1': VIDEO}})}</script>"
).encode()
URL = "http://tiktok.invalid/@me/video/1"
CALLS = ["url", "from_url", "info", "bytes", "stream"]


class LocalProxy:
    def __init__(self):
        self.requests: list[str] = []
        self.logins: list[str] = []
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
                await reader.readexactly(1)
                user, password = [
                    await reader.readexactly((await reader.readexactly(1))[0])
                    for _ in range(2)
                ]
                self.logins.append(f"{user.decode()}:{password.decode()}")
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
    if call == "from_url":
        return (await api.video.from_url(url, **kwargs)).id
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

    assert result == {"url": "1", "from_url": "1", "info": VIDEO}.get(call, PAGE)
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
@pytest.mark.parametrize("mapping", [MappingProxyType, UserDict])
@pytest.mark.parametrize("key", ["server", "http"])
async def test_a_session_proxy_can_be_any_mapping(proxy, call, mapping, key):
    address = f"http://made-up-user:made-up-password@{proxy.address}"

    await run(make_api(mapping({key: address})), call)

    [request] = proxy.requests
    login = base64.b64encode(b"made-up-user:made-up-password").decode()
    assert f"proxy-authorization: basic {login}".lower() in request.lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_the_username_and_password_replace_a_login_in_the_address(proxy, call):
    await run(make_api({"server": f"http://old:login@{proxy.address}", **LOGIN}), call)

    [request] = proxy.requests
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

    assert result == {"url": "1", "from_url": "1", "info": VIDEO}.get(call, PAGE)
    assert len(proxy.requests) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
async def test_environment_proxies_work_without_a_session_proxy(
    proxy, call, monkeypatch
):
    monkeypatch.delenv("http_proxy", raising=False)
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.setenv("HTTP_PROXY", f"http://{proxy.address}")
    monkeypatch.setenv("NO_PROXY", "localhost")
    if call != "stream":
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
@pytest.mark.parametrize("call", ["info", "bytes"])
async def test_requests_in_background_tasks_finish_before_the_program_ends(proxy, call):
    api = make_api({"server": f"http://{proxy.address}"})
    tasks = [asyncio.create_task(run(api, call)) for _ in range(3)]

    for _ in range(3):
        await asyncio.sleep(0)

    assert [task.done() for task in tasks] == [True] * 3


@pytest.mark.asyncio
@pytest.mark.parametrize("call", ["bytes", "stream"])
@pytest.mark.parametrize(
    "scheme, host",
    [("http", "tiktok.invalid"), ("socks5", "tiktok.invalid"), ("socks4", "127.0.0.1")],
)
async def test_every_address_of_a_video_is_asked_through_the_session_proxy(
    proxy, call, scheme, host
):
    video = make_api({"server": f"{scheme}://{proxy.address}"}).video(id="1")
    addresses = [f"http://{host}:9/download", f"http://{host}:9/play"]
    video.as_dict = {"video": {"downloadAddr": addresses[0], "playAddr": addresses[1]}}

    result = await video.bytes(stream=call == "stream")
    if call == "stream":
        result = b"".join([chunk async for chunk in result])

    assert result == PAGE
    paths = [request.split(" ")[1].split(":9")[-1] for request in proxy.requests]
    assert paths == ["/download", "/play"]


@pytest.mark.asyncio
async def test_other_tasks_run_while_a_video_is_streamed(proxy):
    proxy.release.clear()
    too_late = threading.Timer(5, proxy.release.set)
    too_late.start()
    task = asyncio.create_task(
        run(make_api({"server": f"http://{proxy.address}"}), "stream")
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
async def test_from_url_lets_other_tasks_run(proxy):
    api = make_api({"server": proxy.address})
    proxy.release.clear()

    lookup = asyncio.create_task(api.video.from_url(URL))
    while not proxy.requests:
        await asyncio.sleep(0.01)

    assert not lookup.done()
    proxy.release.set()
    video = await lookup
    assert (type(video), video.id, video.url) == (api.video, "1", URL)


@pytest.mark.asyncio
@pytest.mark.parametrize("call", ["url", "info", "bytes"])
@pytest.mark.parametrize("name", ["REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"])
async def test_certificates_from_the_environment_are_used(monkeypatch, call, name):
    monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
    monkeypatch.setenv(name, "/missing/certificates.pem")

    with pytest.raises(OSError, match=r"missing/certificates\.pem"):
        await run(make_api(None), call, url="https://127.0.0.1:9/")


LIMITS = pytest.mark.parametrize(
    "session_proxy, ignores, kwargs, verify, timeout",
    [
        (None, False, {}, True, None),
        ({"server": "http://127.0.0.1:9"}, False, {}, True, (30, 60)),
        ({"server": "http://127.0.0.1:9"}, True, {}, False, (30, 60)),
        ({"server": "http://127.0.0.1:9"}, Mock(), {}, True, (30, 60)),
        (UserDict(server="http://127.0.0.1:9"), True, {}, False, (30, 60)),
        ({"server": "http://127.0.0.1:9"}, True, {"proxy": {}}, True, None),
        (None, False, {"proxy": {"http": "http://127.0.0.1:9"}}, True, None),
    ],
)


@pytest.mark.asyncio
@LIMITS
@pytest.mark.parametrize("call", ["url", "info", "bytes"])
async def test_ignored_https_errors_and_time_limits(
    monkeypatch, call, session_proxy, ignores, kwargs, verify, timeout
):
    sent = []

    def send(adapter, request, **options):
        sent.append((options["verify"], options["timeout"]))
        raise requests.exceptions.ConnectionError

    monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
    monkeypatch.delenv("CURL_CA_BUNDLE", raising=False)
    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
    api = make_api(session_proxy)
    api.sessions[0]._ignore_https_errors = ignores

    with pytest.raises(requests.exceptions.ConnectionError):
        await run(api, call, **kwargs)

    assert sent == [(verify, 10 if call == "url" else timeout)]


@pytest.mark.asyncio
@pytest.mark.parametrize("call", ["url", "from_url", "info", "bytes"])
@pytest.mark.parametrize("kwargs, shown", [({}, 0), ({"proxy": {}}, 1)])
async def test_ignored_https_errors_print_no_warning(monkeypatch, call, kwargs, shown):
    def send(adapter, request, **options):
        warnings.warn("made to host made-up", InsecureRequestWarning, stacklevel=2)
        raise requests.exceptions.ConnectionError

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
    api = make_api({"server": "http://127.0.0.1:9"})
    api.sessions[0]._ignore_https_errors = True

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with pytest.raises(requests.exceptions.ConnectionError):
            await run(api, call, **kwargs)

    assert [item.category for item in caught] == [InsecureRequestWarning] * shown


@pytest.mark.asyncio
@pytest.mark.parametrize("ignores", [True, False])
async def test_from_url_only_ignores_https_errors_in_the_main_thread(
    monkeypatch, ignores
):
    threads = []

    def send(adapter, request, **options):
        threads.append(threading.current_thread())
        raise requests.exceptions.ConnectionError

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
    api = make_api({"server": "http://127.0.0.1:9"})
    api.sessions[0]._ignore_https_errors = ignores

    with pytest.raises(requests.exceptions.ConnectionError):
        await api.video.from_url(URL)

    assert (threads == [threading.main_thread()]) is ignores


@pytest.mark.asyncio
@pytest.mark.parametrize("ignores", [True, False])
async def test_from_url_stays_on_one_session(monkeypatch, ignores):
    sent = []
    release = threading.Event()
    asyncio.get_running_loop().set_default_executor(ThreadPoolExecutor(1))
    busy = asyncio.create_task(asyncio.to_thread(release.wait, 5))
    await asyncio.sleep(0)

    def send(adapter, request, **options):
        sent.append(options["proxies"]["http"])
        raise requests.exceptions.ConnectionError

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
    monkeypatch.setattr("random.choice", Mock(side_effect=[1, 0]))
    api = make_api({"server": "http://127.0.0.1:9"})
    api.sessions += make_api({"server": "http://127.0.0.2:9"}).sessions
    for session in api.sessions:
        session._ignore_https_errors = ignores

    lookup = asyncio.create_task(api.video.from_url(URL))
    await asyncio.sleep(0)
    del api.sessions[0]
    release.set()
    with pytest.raises(requests.exceptions.ConnectionError):
        await lookup

    assert await busy
    assert sent == ["http://127.0.0.2:9"]


@pytest.mark.asyncio
@LIMITS
async def test_a_stream_gets_its_own_transport_only_with_a_proxy(
    monkeypatch, session_proxy, ignores, kwargs, verify, timeout
):
    clients = []

    def client(**options):
        clients.append((options["transport"], options["timeout"]))
        raise httpx.ConnectError("")

    monkeypatch.setattr(httpx, "AsyncHTTPTransport", lambda **options: options)
    monkeypatch.setattr(httpx, "AsyncClient", client)
    api = make_api(session_proxy)
    api.sessions[0]._ignore_https_errors = ignores

    with pytest.raises(httpx.ConnectError):
        await run(api, "stream", **kwargs)

    [(transport, limit)] = clients
    assert limit == 30
    if (session_proxy and not kwargs) or kwargs.get("proxy"):
        assert transport["verify"] is verify
        assert transport["proxy"].url == "http://127.0.0.1:9"
    else:
        assert transport is None


@pytest.mark.asyncio
@pytest.mark.parametrize("session", [Mock, MagicMock])
async def test_a_video_is_streamed_with_a_mocked_session(proxy, session):
    api = make_api(None)
    api.sessions = [session(headers={}, _died=False)]

    assert await run(api, "stream", url=f"http://{proxy.address}/") == PAGE


@pytest.mark.asyncio
@pytest.mark.parametrize("call", ["info", "bytes"])
@pytest.mark.parametrize("scheme", ["http", "https"])
async def test_a_proxy_that_never_answers_raises_an_error(
    monkeypatch, proxy, call, scheme
):
    send = requests.adapters.HTTPAdapter.send

    def send_sooner(adapter, request, timeout=None, **options):
        sooner = tuple(seconds / 200 for seconds in timeout)
        return send(adapter, request, timeout=sooner, **options)

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send_sooner)
    proxy.release.clear()
    api = make_api({"server": f"http://{proxy.address}"})

    with pytest.raises((requests.exceptions.Timeout, requests.exceptions.ProxyError)):
        await run(api, call, url=f"{scheme}://tiktok.invalid/@me/video/1")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "call, options",
    [
        ("url", {"url", "allow_redirects", "headers", "proxies", "timeout"}),
        ("info", {"headers", "proxies"}),
        ("bytes", {"headers", "cookies"}),
    ],
)
@pytest.mark.parametrize("session", [None, Mock, MagicMock])
async def test_a_call_without_a_proxy_passes_the_same_options_as_7_5_0(
    monkeypatch, call, options, session
):
    sent = []

    def send(*args, **kwargs):
        sent.append((len(args), set(kwargs)))
        return SimpleNamespace(
            url=URL, status_code=200, text=PAGE.decode(), content=PAGE, cookies=[]
        )

    monkeypatch.setattr(requests, "get", send)
    monkeypatch.setattr(requests, "head", send)
    api = make_api(None)
    api.set_session_cookies = lambda session, cookies: asyncio.sleep(0)
    if session:
        api.sessions = [session(headers={}, _died=False)]

    await run(api, call)

    assert sent == [(0 if call == "url" else 1, options)]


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
        MappingProxyType({"server": "http://127.0.0.1:9", **LOGIN}),
        MappingProxyType({"http": "http://made-up-user:made-up pass#word@127.0.0.1:9"}),
        UserDict(http="http://made-up-user:made-up pass#word@127.0.0.1:9"),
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
@pytest.mark.parametrize(
    "server, address",
    [
        ("http://made-up-host.invalid:1", "made-up"),
        ("made-up-host.invalid:1", "made-up"),
        ("http://[::ffff:127.0.0.1]:9", "::ffff"),
        ("socks5://[::ffff:127.0.0.1]:9", "::ffff"),
        ("http://ma\u00dfe-up.invalid:1", "xn--"),
        ("http://LOCALHOST.:9", "localhost"),
    ],
)
async def test_proxy_errors_hide_the_proxy_address(call, server, address):
    with pytest.raises(Exception) as error:  # noqa: B017
        await run(make_api({"server": server}), call)

    shown = "".join(traceback.format_exception(None, error.value, None))
    assert address not in f"{shown} {error.value!r}"


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize(
    "server", ["socks5://{}", "socks://{}", "socks5://made-up-user:made-up-password@{}"]
)
async def test_a_socks_proxy_is_used(proxy, caplog, call, server):
    caplog.set_level(logging.DEBUG)
    api = make_api({"server": server.format(proxy.address)})

    assert await run(api, call) == {"url": "1", "from_url": "1", "info": VIDEO}.get(
        call, PAGE
    )

    assert len(proxy.requests) == 1
    assert "made-up" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize("source", ["session", "call", "environment"])
async def test_a_socks_login_goes_only_to_the_proxy(monkeypatch, proxy, call, source):
    login = {"username": "us\u00e9r", "password": "\u043f@:/%41"}
    scheme = "socks5" if call == "stream" else "socks5h"
    server = f"{scheme}://us%C3%A9r:%D0%BF%40%3A%2F%2541@{proxy.address}"
    api = make_api(None)
    kwargs = {}
    if source == "session":
        api = make_api({"server": f"socks5://{proxy.address}", **login})
    elif source == "call":
        kwargs = {"proxy": {"http": server.replace("socks", "SOCKS")}}
    else:
        monkeypatch.delenv("NO_PROXY")
        monkeypatch.setenv("http_proxy", server)

    await run(api, call, url="http://vm.tiktok.invalid/short", **kwargs)

    assert proxy.logins == ["us\u00e9r:\u043f@:/%41"] * 2
    assert "proxy-authorization" not in "".join(proxy.requests).lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize("scheme, passed", [("socks4", False), ("SOCKS4", True)])
async def test_a_socks4_proxy_is_used(proxy, call, scheme, passed):
    socks4 = {"server": f"{scheme}://{proxy.address}"}
    api = make_api(None if passed else socks4)
    kwargs = {"proxy": socks4} if passed else {}

    result = await run(api, call, url="http://127.0.0.1:9/@me/video/1", **kwargs)

    assert result == {"url": "1", "from_url": "1", "info": VIDEO}.get(call, PAGE)
    assert len(proxy.requests) == 1
