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
async def test_info_names_typed_fields_tiktok_no_longer_fills(checks):
    async def info():
        pass

    fields = {"title": "x", "album": None, "stats": {"video_count": None}}
    details = SimpleNamespace(model_dump=lambda: fields)
    item = SimpleNamespace(info=info, title="x", as_dict={}, details=details)

    result = await checks._info(item, "title")

    assert result == "ok: but details has no album, stats.video_count"
    assert verify_live.is_working(result)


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
@pytest.mark.parametrize("name", ["video_bytes", "video_bytes_from_list"])
async def test_video_bytes_checks_file_and_headers(checks, name, data, leaks, result):
    async def info():
        pass

    async def download():
        if leaks:
            checks.api.sessions[0].headers["range"] = "bytes=0-"
        return data

    small = {"playAddr": "https://a", "size": 1}
    video = SimpleNamespace(info=info, bytes=download, as_dict={"video": small})
    bigger = SimpleNamespace(as_dict={"video": {**small, "size": 2}})
    post = SimpleNamespace(as_dict={"video": small, "imagePost": {}})
    no_address = SimpleNamespace(as_dict={"video": {"playAddr": ""}})
    checks.api.video = lambda url: video
    checks.api.hashtag = lambda id: SimpleNamespace(
        videos=lambda count: stream([post, no_address, bigger, video])
    )
    assert (await getattr(checks, name)()).split(":")[0] == result


@pytest.mark.asyncio
async def test_a_list_without_videos_proves_nothing_about_downloads(checks):
    checks.api.hashtag = lambda id: SimpleNamespace(videos=lambda count: stream([]))
    result = await checks.video_bytes_from_list()
    results = {f"{path}/video_bytes_from_list": result for path in ("library", "retry")}
    assert verify_live.public_status("video_bytes_from_list", results) == "unknown"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "image_urls, result",
    [
        (["https://a", "https://b"], "ok: 2 image link(s)"),
        ([], "error: no image links"),
    ],
)
async def test_video_image_urls_needs_an_image_link(checks, image_urls, result):
    async def info():
        pass

    checks.api.video = lambda url: SimpleNamespace(
        info=info, image_urls=image_urls, as_dict={}
    )
    assert await checks.video_image_urls() == result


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

    async def run(
        check,
        code=tmp_path,
        transports=("library", "page"),
        only=("user_info",),
        **options,
    ):
        for name in only:
            monkeypatch.setattr(verify_live.Checks, name, check)
        await verify_live.run_version(
            str(code), "profile", tmp_path, "x", transports, only, **options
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


EMPTY = "empty: TikTok sent an empty body"
FOUND = "ok: 3 of 3 in 1 request(s)"
NONE = "short: 0 of 3 in 1 request(s)"
NO_PAGES = "error: EmptyResponseException"
REFUSED = "error: InvalidResponseException"


@pytest.mark.parametrize(
    "library, page, retry, status",
    [
        (FOUND, None, None, "working"),
        ("ok", None, None, "working"),
        ("short: 1 of 3 in 1 request(s)", None, None, "working"),
        (EMPTY, EMPTY, FOUND, "flaky"),
        ("timeout: no answer in 60s", None, "ok", "flaky"),
        ("over: 30 of 3 in 1 request(s)", FOUND, "over: 30 of 3", "broken"),
        ("runaway: 3 of 3, stopped at 10 requests", FOUND, "runaway: 3 of 3", "broken"),
        ("runaway: stopped at 10 requests", NONE, "runaway: stopped", "broken"),
        ("error: KeyError", "error: KeyError", "error: KeyError", "broken"),
        ("error: missing sec_uid", "ok", "error: missing sec_uid", "broken"),
        ("error: wrong item_id, " + FOUND, FOUND, "error: wrong item_id", "broken"),
        (REFUSED, FOUND, REFUSED, "broken"),
        ("error: InvalidJSONException", "ok", "error: InvalidJSONException", "broken"),
        (NO_PAGES, FOUND, NO_PAGES, "broken"),
        (EMPTY, FOUND, EMPTY, "broken"),
        (EMPTY, "short: 2 of 3 in 1 request(s)", EMPTY, "broken"),
        (NONE, FOUND, NONE, "broken"),
        ("short: TikTok returned no comments", FOUND, NONE, "broken"),
        (EMPTY, FOUND, "timeout: no answer in 60s", "broken"),
        ("error: KeyError", EMPTY, EMPTY, "broken"),
        (EMPTY, EMPTY, "error: KeyError", "broken"),
        ("over: 30 of 3 in 1 request(s)", "captcha", None, "broken"),
        (EMPTY, EMPTY, EMPTY, "blocked"),
        (NO_PAGES, NO_PAGES, NO_PAGES, "blocked"),
        (EMPTY, NO_PAGES, NO_PAGES, "blocked"),
        ("captcha", None, None, "blocked"),
        (EMPTY, "captcha", None, "blocked"),
        (EMPTY, EMPTY, "captcha", "blocked"),
        (EMPTY, None, None, "unknown"),
        (EMPTY, NONE, EMPTY, "unknown"),
        (NONE, NONE, NONE, "unknown"),
        (REFUSED, REFUSED, REFUSED, "unknown"),
        ("error: InvalidJSONException", "error: JSONDecodeError", None, "unknown"),
        ("error: Error", FOUND, "error: Error", "unknown"),
        ("error: Exception", FOUND, "error: Exception", "unknown"),
        ("error: TimeoutError", FOUND, "error: TargetClosedError", "unknown"),
        ("timeout: no answer in 60s", FOUND, "timeout: no answer in 60s", "unknown"),
        (None, None, None, "unknown"),
    ],
)
def test_public_status(library, page, retry, status):
    paths = {"library": library, "page": page, "retry": retry}
    results = {f"{path}/user_videos": text for path, text in paths.items() if text}
    assert verify_live.public_status("user_videos", results) == status


@pytest.mark.parametrize("name", verify_live.NO_PAGE_PATH)
@pytest.mark.parametrize(
    "result, status",
    [
        ("ok", "working"),
        ("error: InvalidResponseException", "unknown"),
        ("error: the response had no data", "broken"),
        ("error: 13 bytes that are not an mp4", "broken"),
        ("leak: mp4, but the session headers changed", "broken"),
        ("error: no image links", "broken"),
    ],
)
def test_public_status_without_a_page_path(name, result, status):
    results = {f"library/{name}": result, f"retry/{name}": result}
    assert verify_live.public_status(name, results) == status


UNATTENDED = {"transports": ["library", "page", "retry"], "unattended": True}


@pytest.mark.asyncio
async def test_unattended_sends_nothing_more_after_success(run, page):
    async def ok(checks):
        await one_request(checks)
        return "ok"

    assert await run.check(ok, **UNATTENDED) == {"library/user_info": "ok"}
    assert run.api.make_request.await_count == 1
    assert page.evaluate.await_count == 0


@pytest.mark.asyncio
async def test_unattended_tries_the_page_then_retries_once_at_the_end(run):
    async def fail(checks):
        await one_request(checks)
        return EMPTY

    results = await run.check(fail, only=["user_info", "user_videos"], **UNATTENDED)
    assert list(results) == [
        "library/user_info",
        "library/user_videos",
        "page/user_info",
        "page/user_videos",
        "retry/user_info",
        "retry/user_videos",
    ]
    assert run.api.make_request.await_count == 4


@pytest.mark.asyncio
async def test_unattended_skips_the_page_path_video_info_does_not_have(run):
    async def fail(checks):
        raise KeyError

    results = await run.check(fail, only=["video_info"], **UNATTENDED)
    assert list(results) == ["library/video_info", "retry/video_info"]


@pytest.mark.asyncio
async def test_unattended_stops_at_a_captcha_without_waiting(run, page, monkeypatch):
    sleep = AsyncMock()
    monkeypatch.setattr(asyncio, "sleep", sleep)
    page.locator.return_value.locator.return_value.count.return_value = 1
    results = await run.check(
        one_request, only=["user_info", "user_videos"], **UNATTENDED
    )
    assert results == {"library/user_info": "captcha"}
    assert verify_live.public_status("user_info", results) == "blocked"
    assert verify_live.public_status("user_videos", results) == "unknown"
    sleep.assert_not_awaited()
    run.api.make_request.assert_not_awaited()


@pytest.mark.asyncio
async def test_attended_captcha_still_ends_the_run(run, page, monkeypatch):
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    page.locator.return_value.locator.return_value.count.return_value = 1
    with pytest.raises(SystemExit, match="nobody solved the captcha"):
        await run.check(one_request)


@pytest.fixture
def checkout(tmp_path):
    code = tmp_path / "checkout"
    (code / "TikTokApi" / "api").mkdir(parents=True)
    (code / "TikTokApi" / "api" / "video.py").write_text("class Video: pass")
    (code / "TikTokApi" / "__init__.py").write_text("raise ValueError('ms_token=x')")
    (code / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n')
    git = ["git", "-C", str(code), "-c", "user.name=t", "-c", "user.email=t"]
    for command in (["init", "-q"], ["add", "."], ["commit", "-qm", "x"]):
        subprocess.run([*git, *command], check=True)
    return code


@pytest.fixture
def unattended(monkeypatch, tmp_path, checkout):
    def main(*extra):
        monkeypatch.setattr(verify_live.signal, "signal", lambda *args: None)
        argv = ["verify_live.py", "--code", f"now={checkout}", "--only", "user_info"]
        argv += ["--out", str(tmp_path / "out"), "--unattended", str(tmp_path / "runs")]
        monkeypatch.setattr(sys, "argv", [*argv, *extra])
        verify_live.main()

    return main


def test_run_file_has_only_public_fields(unattended, tmp_path, checkout):
    unattended()
    [path] = (tmp_path / "runs").iterdir()
    run = json.loads(path.read_text())
    sha = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"])
    assert run == {
        "run_id": path.stem,
        "sha": sha.decode().strip(),
        "version": "1.2.3",
        "checked_at": run["checked_at"],
        "connection": "home",
        "results": {"user_info": "unknown"},
    }
    assert path.stem == run["checked_at"].replace(":", "-") + "-home"


@pytest.fixture
def checkout_with_photos(checkout):
    (checkout / "TikTokApi" / "api" / "video.py").write_text("image_urls = []")
    git = ["git", "-C", str(checkout), "-c", "user.name=t", "-c", "user.email=t"]
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "x"], check=True)


def only_photos_and_users(unattended, tmp_path):
    unattended("--only", "user_info", "video_image_urls")
    [path] = (tmp_path / "runs").iterdir()
    return json.loads(path.read_text())["results"]


def test_this_version_has_every_feature():
    repo = Path(__file__).parents[2]
    assert verify_live.available(repo, verify_live.CHECKS) == verify_live.CHECKS


def test_a_feature_the_version_does_not_have_is_left_out(unattended, tmp_path):
    assert only_photos_and_users(unattended, tmp_path) == {"user_info": "unknown"}


@pytest.mark.usefixtures("checkout_with_photos")
def test_a_feature_the_version_has_is_kept(unattended, tmp_path):
    assert only_photos_and_users(unattended, tmp_path) == {
        "user_info": "unknown",
        "video_image_urls": "unknown",
    }


def test_no_run_file_when_the_version_has_none_of_the_features(unattended, tmp_path):
    with pytest.raises(SystemExit, match="none of these features"):
        unattended("--only", "video_image_urls")
    assert not (tmp_path / "runs").exists()


@pytest.mark.asyncio
async def test_a_feature_the_version_does_not_have_is_not_checked(run):
    only = ["user_info", "video_image_urls"]
    results = await run.check(one_request, only=only, transports=["library"])
    assert results == {"library/user_info": "library"}


def test_uncommitted_library_changes_are_refused(unattended, tmp_path, checkout):
    (checkout / "TikTokApi" / "__init__.py").write_text("changed")
    with pytest.raises(SystemExit, match="commit the library changes first"):
        unattended()
    assert not (tmp_path / "runs").exists()


@pytest.mark.parametrize("extra", [["--code", "b=."], ["--transport", "page"]])
def test_unattended_takes_one_version_and_every_path(unattended, extra):
    with pytest.raises(SystemExit):
        unattended(*extra)
