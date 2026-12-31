import asyncio
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from TikTokApi.exceptions import EmptyResponseException

SCRIPT = Path(__file__).parents[2] / ".agents/skills/verify-live/scripts/verify_live.py"
spec = importlib.util.spec_from_file_location("verify_live", SCRIPT)
verify_live = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify_live)


class Item:
    def __init__(self, **data):
        self.as_dict = data


async def stream(items, error=None):
    for item in items:
        yield item
    if error:
        raise error


@pytest.fixture
def checks():
    session = SimpleNamespace(headers={"user-agent": "test"})
    return verify_live.Checks(SimpleNamespace(sessions=[session]), [])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "found, verdict", [(3, "ok"), (30, "over"), (1, "short"), (0, "short")]
)
async def test_take_compares_items_with_count(checks, found, verdict):
    result = await checks._take(stream([Item()] * found), 3)
    assert result == f"{verdict}: {found} of 3 in 0 request(s)"


@pytest.mark.asyncio
async def test_take_fails_when_a_key_field_is_missing(checks):
    User = type("User", (Item,), {"sec_uid": "s", "username": "u", "user_id": None})
    assert await checks._take(stream([User()]), 1) == "error: missing user_id"


@pytest.mark.asyncio
async def test_take_reports_endless_paging(checks):
    result = await checks._take(stream([Item()], verify_live.TooManyRequests()), 3)
    assert result == "runaway: 1 of 3, stopped at 10 requests"


@pytest.mark.asyncio
@pytest.mark.parametrize("value, result", [("x", "ok"), (None, "error")])
async def test_info_needs_data_from_tiktok(checks, value, result):
    async def info():
        pass

    item = SimpleNamespace(info=info, name=value, as_dict={})
    assert (await checks._info(item, "name")).split(":")[0] == result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "item_id, prefix",
    [(verify_live.BUSY_VIDEO_ID, ""), ("1", "error: wrong item_id, ")],
)
async def test_comment_replies_checks_the_item_id_sent(checks, item_id, prefix):
    def replies(count):
        checks.calls.append(("url", {"item_id": item_id}))
        return stream([Item()] * count)

    comment = Item(reply_comment_total=3)
    comment.replies = replies
    checks.api.video = lambda id: SimpleNamespace(
        comments=lambda count: stream([comment])
    )
    result = await checks.comment_replies()
    assert result == f"{prefix}ok: 3 of 3 in 1 request(s)"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "data, leaks, result",
    [
        (b"\0\0\0\0ftyp", False, "ok"),
        (b"\0\0\0\0ftyp", True, "leak"),
        (b"<html></html>", False, "error"),
    ],
)
async def test_video_bytes_checks_file_and_headers(checks, data, leaks, result):
    async def info():
        pass

    async def download():
        if leaks:
            checks.api.sessions[0].headers["range"] = "bytes=0-"
        return data

    checks.api.video = lambda url: SimpleNamespace(info=info, bytes=download)
    assert (await checks.video_bytes()).split(":")[0] == result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error, result",
    [
        (verify_live.EmptyBody(), "empty: TikTok sent an empty body"),
        (EmptyResponseException("", "empty"), "empty: TikTok sent an empty body"),
        (EmptyResponseException({}, "pages"), "error: EmptyResponseException"),
        (verify_live.TooManyRequests(), "runaway: stopped at 10 requests"),
        (asyncio.TimeoutError(), "timeout: no answer in 60s"),
        (KeyError("user"), "error: KeyError"),
    ],
)
async def test_run_check_names_the_failure(checks, error, result):
    async def fail():
        raise error

    checks.user_info = fail
    assert await verify_live.run_check(checks, "user_info") == result


def test_report_shows_types_but_not_values(tmp_path, checks):
    checks._record(Item(text="private words", likes=5, sticker=None))
    checks._record(Item(sticker="later"))
    (tmp_path / "branch.json").write_text(
        json.dumps(
            {"results": {"page/user_info": "ok"}, "attributes": checks.attributes}
        )
    )
    verify_live.write_report(tmp_path, ["main", "branch"], ["page"], ["user_info"])
    report = (tmp_path / "report.md").read_text()
    assert "| `user_info` | did not run | ok |" in report
    assert "- **Item**: `likes` int, `sticker` str, `text` str" in report
    assert "private words" not in report


def test_report_names_regressions_and_checks_that_prove_nothing(tmp_path):
    results = {
        "main": {"user_liked": "empty", "user_info": "ok", "user_videos": "ok: 3 of 3"},
        "branch": {"user_liked": "empty", "user_info": "ok", "user_videos": "empty"},
    }
    for label, run in results.items():
        run = {f"library/{name}": result for name, result in run.items()}
        data = json.dumps({"results": run, "attributes": {}})
        (tmp_path / f"{label}.json").write_text(data)
    verify_live.write_report(tmp_path, results, ["library"], results["main"])
    report = (tmp_path / "report.md").read_text()
    assert "**Worse on branch:** `user_videos`\n" in report
    assert "**Not ok on any version, proves nothing:** `user_liked`\n" in report


@pytest.fixture
def page():
    page = MagicMock()
    page.evaluate = AsyncMock(return_value='{"sent_by": "page"}')
    page.screenshot = AsyncMock()
    page.is_closed.return_value = False
    visible = page.locator.return_value.locator.return_value
    visible.count = AsyncMock(return_value=0)
    visible.get_by_role.return_value.first.count = AsyncMock(return_value=0)
    return page


@pytest.fixture
def run(monkeypatch, tmp_path, page):
    chromium = MagicMock(launch_persistent_context=AsyncMock())

    class Api:
        sessions = [SimpleNamespace(page=page, params={}, headers={})]
        make_request = AsyncMock(return_value={"sent_by": "library"})

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def create_sessions(self, browser_context_factory, **kwargs):
            await browser_context_factory(SimpleNamespace(chromium=chromium))

    package = ModuleType("TikTokApi")
    package.__file__ = str(tmp_path / "TikTokApi" / "__init__.py")
    package.TikTokApi = Api
    monkeypatch.setitem(sys.modules, "TikTokApi", package)
    monkeypatch.setattr(sys, "path", sys.path[:])

    async def run(check, code=tmp_path):
        monkeypatch.setattr(verify_live.Checks, "user_info", check)
        await verify_live.run_version(
            str(code), "profile", tmp_path, "x", ["library", "page"], ["user_info"]
        )
        return json.loads((tmp_path / "x.json").read_text())["results"]

    return SimpleNamespace(
        check=run, api=Api, launch=chromium.launch_persistent_context
    )


async def one_request(checks):
    return (await checks.api.make_request("url", params={}))["sent_by"]


@pytest.mark.asyncio
async def test_browser_is_visible_and_muted(run):
    await run.check(one_request)
    run.launch.assert_awaited_once_with(
        "profile", headless=False, args=["--mute-audio"]
    )


@pytest.mark.asyncio
async def test_each_transport_sends_its_own_requests(run):
    assert await run.check(one_request) == {
        "library/user_info": "library",
        "page/user_info": "page",
    }


@pytest.mark.asyncio
async def test_empty_page_body_is_reported(run, page):
    page.evaluate.return_value = ""
    results = await run.check(one_request)
    assert results["page/user_info"] == "empty: TikTok sent an empty body"


@pytest.mark.asyncio
async def test_each_check_gets_ten_requests(run, page):
    async def endless(checks):
        while True:
            await one_request(checks)

    results = await run.check(endless)
    assert set(results.values()) == {"runaway: stopped at 10 requests"}
    assert run.api.make_request.await_count == 10
    assert page.evaluate.await_count == 10


@pytest.mark.asyncio
async def test_stalled_request_times_out(run, monkeypatch):
    monkeypatch.setattr(verify_live, "REQUEST_TIMEOUT", 0.01)

    async def stall(*args, **kwargs):
        await asyncio.sleep(30)

    run.api.make_request.side_effect = stall
    results = await run.check(one_request)
    assert results["library/user_info"] == "timeout: no answer in 0.01s"


@pytest.mark.asyncio
async def test_result_is_kept_when_the_check_closes_the_page(run, page):
    page.is_closed.return_value = True
    assert await run.check(one_request) == {"library/user_info": "library"}


@pytest.mark.asyncio
async def test_other_checkout_is_refused(run, tmp_path):
    with pytest.raises(SystemExit, match="expected it under"):
        await run.check(one_request, code=tmp_path / "other")


@pytest.mark.asyncio
async def test_captcha_waits_for_a_person(page, monkeypatch):
    sleep = AsyncMock()
    monkeypatch.setattr(asyncio, "sleep", sleep)
    captcha = page.locator.return_value.locator.return_value.count
    captcha.side_effect = [1, 1, 0]
    await verify_live.clear_page(page)
    assert sleep.await_count == 2

    captcha.side_effect = None
    captcha.return_value = 1
    with pytest.raises(SystemExit, match="nobody solved the captcha"):
        await verify_live.clear_page(page)


def test_run_limit_stops_browsers_and_still_reports(monkeypatch, tmp_path):
    started = []

    class Popen(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            started.append(self)

    (tmp_path / "TikTokApi.py").write_text("import time; time.sleep(30)")
    monkeypatch.setattr(subprocess, "Popen", Popen)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(verify_live, "RUN_TIMEOUT", 0)
    monkeypatch.setattr(verify_live.signal, "signal", lambda *args: None)
    out = tmp_path / "out"
    argv = ["verify_live.py", "--code", f"a={tmp_path}", "--code", f"b={tmp_path}"]
    monkeypatch.setattr(sys, "argv", [*argv, "--out", str(out)])
    verify_live.main()
    assert [run.returncode is not None for run in started] == [True, True]
    assert not list(tmp_path.glob("verify-live-profiles-*"))
    assert (
        "| `user_info` | did not run | did not run |" in (out / "report.md").read_text()
    )


@pytest.mark.parametrize("labels", [["a", "a"], ["fix/a"]])
def test_labels_that_would_lose_results_are_refused(monkeypatch, labels):
    monkeypatch.setattr(verify_live.signal, "signal", lambda *args: None)
    argv = [part for label in labels for part in ("--code", f"{label}=.")]
    monkeypatch.setattr(sys, "argv", ["verify_live.py", *argv])
    with pytest.raises(SystemExit):
        verify_live.main()
