from __future__ import annotations

import argparse
import asyncio
import inspect
import itertools
import json
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

from playwright.async_api import Error as PlaywrightError

VIDEO_URL = "https://www.tiktok.com/@davidteathercodes/video/7074717081563942186"
PHOTO_URL = "https://www.tiktok.com/@nasa/photo/7666116075708239117"
BUSY_VIDEO_ID = "7248300636498890011"
USERNAME = "charlidamelio"
SEC_UID = "MS4wLjABAAAA-VASjiXTh7wDDyXvjk10VFhMWUAoxr8bgfO1kAL1-9s"
PUBLIC_LIKES_SEC_UID = (
    "MS4wLjABAAAAHjhwCIwmvzVZfRrDAZ2aZy74LciLnoyaPfM2rrX9N7bwbWMFuwTFG4YrByYvsH5c"
)
HASHTAG = "cooking"
HASHTAG_ID = "18973"
SOUND_ID = "7016547803243022337"
PLAYLIST_ID = "7281443725770476321"

CAPTCHA = "[class*='captcha' i], [id*='captcha' i]"
DIALOG = "[role='dialog'], [class*='modal' i], tiktok-cookie-banner"
DISMISS = ["Skip", "Not now", "Maybe later", "Decline optional cookies", "Close"]
KEY_FIELDS = {
    "User": ["user_id", "sec_uid", "username"],
    "Video": ["id", "author", "create_time"],
    "Comment": ["id", "text", "author"],
    "Playlist": ["id", "name", "creator"],
}
REQUEST_TIMEOUT = 60
MAX_REQUESTS = 10
PERSON_TIMEOUT = 900
RUN_TIMEOUT = 1800

STATUSES = ["working", "flaky", "broken", "blocked", "unknown"]
CONNECTION = "home"
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
NO_PAGE_PATH = [
    "video_info",
    "video_bytes",
    "video_bytes_from_list",
    "video_image_urls",
]
REFUSALS = ["error: InvalidResponseException", "error: InvalidJSONException"]
BROWSER_ERRORS = ["Error", "Exception", "TargetClosedError", "TimeoutError"]


class EmptyBody(Exception):
    pass


class TooManyRequests(Exception):
    pass


class CaptchaShown(SystemExit):
    pass


async def clear_page(page, patience=PERSON_TIMEOUT):
    waited = 0
    while await page.locator(CAPTCHA).locator("visible=true").count():
        if waited >= patience:
            raise CaptchaShown("nobody solved the captcha, stopping")
        if waited == 0:
            print("\aCAPTCHA: solve it in the browser window", flush=True)
        waited += 1
        await asyncio.sleep(1)

    dialogs = page.locator(DIALOG).locator("visible=true")
    for name in DISMISS:
        button = dialogs.get_by_role("button", name=name, exact=True).first
        if await button.count():
            try:
                await button.click(timeout=3000)
                print(f"dismissed a popup with {name!r}", flush=True)
            except PlaywrightError:
                print(f"could not dismiss a popup with {name!r}", flush=True)
            return


class Checks:
    def __init__(self, api, calls):
        self.api = api
        self.calls = calls
        self.attributes = {}
        self.first_headers = dict(api.sessions[0].headers or {})

    def _record(self, item):
        seen = self.attributes.setdefault(type(item).__name__, {})
        for key, value in getattr(item, "as_dict", {}).items():
            if value is not None or key not in seen:
                seen[key] = type(value).__name__

    async def _take(self, items, count):
        found = 0
        missing = set()
        try:
            async for item in items:
                self._record(item)
                fields = KEY_FIELDS.get(type(item).__name__, [])
                missing.update(f for f in fields if getattr(item, f, None) is None)
                found += 1
        except TooManyRequests:
            return f"runaway: {found} of {count}, stopped at {MAX_REQUESTS} requests"
        if missing:
            return f"error: missing {', '.join(sorted(missing))}"
        verdict = "ok" if found == count else "over" if found > count else "short"
        return f"{verdict}: {found} of {count} in {len(self.calls)} request(s)"

    async def _info(self, item, filled_by_tiktok):
        await item.info()
        self._record(item)
        if getattr(item, filled_by_tiktok, None) is None:
            return "error: the response had no data"
        if details := getattr(item, "details", None):
            fields = details.model_dump()
            stats = fields.pop("stats", {})
            fields.update({f"stats.{name}": stats[name] for name in stats})
            if empty := [name for name, value in fields.items() if value is None]:
                return f"ok: but details has no {', '.join(empty)}"
        return "ok"

    async def trending_videos(self):
        return await self._take(self.api.trending.videos(count=3), 3)

    async def user_info(self):
        return await self._info(self.api.user(username=USERNAME), "user_id")

    async def user_videos(self):
        return await self._take(self.api.user(sec_uid=SEC_UID).videos(count=3), 3)

    async def user_liked(self):
        user = self.api.user(sec_uid=PUBLIC_LIKES_SEC_UID)
        return await self._take(user.liked(count=3), 3)

    async def user_playlists(self):
        playlist = self.api.playlist(id=PLAYLIST_ID)
        await playlist.info()
        self.calls.clear()
        return await self._take(playlist.creator.playlists(count=3), 3)

    async def playlist_info(self):
        return await self._info(self.api.playlist(id=PLAYLIST_ID), "name")

    async def playlist_videos(self):
        return await self._take(self.api.playlist(id=PLAYLIST_ID).videos(count=35), 35)

    async def hashtag_info(self):
        return await self._info(self.api.hashtag(name=HASHTAG), "id")

    async def hashtag_videos(self):
        return await self._take(self.api.hashtag(id=HASHTAG_ID).videos(count=3), 3)

    async def sound_info(self):
        return await self._info(self.api.sound(id=SOUND_ID), "title")

    async def sound_videos(self):
        return await self._take(self.api.sound(id=SOUND_ID).videos(count=3), 3)

    async def search_users(self):
        return await self._take(self.api.search.users(USERNAME, count=3), 3)

    async def video_comments(self):
        return await self._take(self.api.video(id=BUSY_VIDEO_ID).comments(count=3), 3)

    async def comment_replies(self):
        comments = [
            comment
            async for comment in self.api.video(id=BUSY_VIDEO_ID).comments(count=20)
        ]
        if not comments:
            return "short: TikTok returned no comments"
        comment = max(comments, key=lambda c: c.as_dict.get("reply_comment_total") or 0)
        self.calls.clear()
        result = await self._take(comment.replies(count=3), 3)
        sent = {str(params["item_id"]) for _, params in self.calls}
        return result if sent == {BUSY_VIDEO_ID} else f"error: wrong item_id, {result}"

    async def video_related_videos(self):
        video = self.api.video(id=BUSY_VIDEO_ID)
        return await self._take(video.related_videos(count=3), 3)

    async def video_info(self):
        return await self._info(self.api.video(url=VIDEO_URL), "create_time")

    async def video_bytes(self):
        video = self.api.video(url=VIDEO_URL)
        await video.info()
        return self._file(await video.bytes())

    async def video_bytes_from_list(self):
        videos = [
            video
            async for video in self.api.hashtag(id=HASHTAG_ID).videos(count=10)
            if "imagePost" not in video.as_dict
            and video.as_dict["video"].get("playAddr")
        ]
        if not videos:
            return "short: TikTok returned no videos"
        smallest = min(videos, key=lambda video: video.as_dict["video"]["size"])
        return self._file(await smallest.bytes())

    def _file(self, data):
        if data[4:8] != b"ftyp":
            return f"error: {len(data)} bytes that are not an mp4"
        if self.first_headers != (self.api.sessions[0].headers or {}):
            return "leak: mp4, but the session headers changed"
        return "ok: mp4, session headers unchanged"

    async def video_image_urls(self):
        video = self.api.video(url=PHOTO_URL)
        await video.info()
        self._record(video)
        if not video.image_urls:
            return "error: no image links"
        return f"ok: {len(video.image_urls)} image link(s)"


CHECKS = [
    name
    for name, _ in inspect.getmembers(Checks, inspect.iscoroutinefunction)
    if not name.startswith("_")
]


def available(code, only):
    video = Path(code) / "TikTokApi/api/video.py"
    if video.exists() and "image_urls" in video.read_text():
        return list(only)
    return [name for name in only if name != "video_image_urls"]


async def run_check(checks, name):
    checks.calls.clear()
    try:
        return await getattr(checks, name)()
    except TooManyRequests:
        return f"runaway: stopped at {MAX_REQUESTS} requests"
    except asyncio.TimeoutError:
        return f"timeout: no answer in {REQUEST_TIMEOUT}s"
    except Exception as error:
        if isinstance(error, EmptyBody) or getattr(error, "raw_response", None) == "":
            return "empty: TikTok sent an empty body"
        traceback.print_exc()
        return f"error: {type(error).__name__}"


def got_data(result):
    kind, _, detail = result.partition(": ")
    if kind in ("short", "runaway"):
        return re.match("[1-9]", detail) is not None
    return kind in ("ok", "over")


def is_working(result):
    return got_data(result) and result.split(":")[0] in ("ok", "short")


def is_empty(result):
    return result.startswith("empty") or result == "error: EmptyResponseException"


def failure_status(name, library, page):
    kind, _, detail = library.partition(": ")
    if name in NO_PAGE_PATH and kind == "error" and detail.isidentifier():
        return "unknown"
    if is_empty(library) or kind == "short" or library in REFUSALS:
        if got_data(page):
            return "broken"
        return "blocked" if is_empty(library) and is_empty(page) else "unknown"
    if kind in ("over", "runaway", "leak"):
        return "broken"
    if kind == "error" and detail not in BROWSER_ERRORS:
        return "broken"
    return "unknown"


def public_status(name, results):
    library, page, retry = (
        results.get(f"{path}/{name}", "did not run")
        for path in ("library", "page", "retry")
    )
    if is_working(library):
        return "working"
    if is_working(retry):
        return "flaky"
    tries = [failure_status(name, result, page) for result in (library, retry)]
    if "broken" in tries:
        return "broken"
    if "captcha" in (library, page, retry) or "blocked" in tries:
        return "blocked"
    return "unknown"


def is_needed(transport, name, results):
    if transport == "library":
        return True
    if transport == "page" and name in NO_PAGE_PATH:
        return False
    return not is_working(results[f"library/{name}"])


async def run_version(code, profile, out, label, transports, only, unattended=False):
    sys.path.insert(0, code)
    import TikTokApi as package

    if not Path(package.__file__).is_relative_to(code):
        raise SystemExit(f"imported {package.__file__}, expected it under {code}")

    async def muted_visible_browser(playwright):
        return await playwright.chromium.launch_persistent_context(
            profile, headless=False, args=["--mute-audio"]
        )

    results, calls = {}, []
    async with package.TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1,
            sleep_after=3,
            timeout=120000,
            browser_context_factory=muted_visible_browser,
        )
        page = api.sessions[0].page
        library_request = api.make_request

        async def page_request(url, params=None, **kwargs):
            merged = {**api.sessions[0].params, **params}
            query = urlencode({k: v for k, v in merged.items() if v is not None})
            body = await page.evaluate(
                "async url => (await fetch(url)).text()", f"{url}?{query}"
            )
            if not body:
                raise EmptyBody
            return json.loads(body)

        def recorded(request):
            async def send(url, headers=None, params=None, **kwargs):
                await clear_page(page, 0 if unattended else PERSON_TIMEOUT)
                if len(calls) == MAX_REQUESTS:
                    raise TooManyRequests
                calls.append((url, dict(params)))
                return await asyncio.wait_for(
                    request(url, headers=headers, params=params, **kwargs),
                    REQUEST_TIMEOUT,
                )

            return send

        checks = Checks(api, calls)
        try:
            for transport, name in itertools.product(transports, available(code, only)):
                if unattended and not is_needed(transport, name, results):
                    continue
                api.make_request = recorded(
                    page_request if transport == "page" else library_request
                )
                try:
                    result = await run_check(checks, name)
                except CaptchaShown:
                    if not unattended:
                        raise
                    result = "captcha"
                results[f"{transport}/{name}"] = result
                print(f"{label} {transport} {name}: {result}", flush=True)
                if result == "captcha":
                    break
                if page.is_closed():
                    print(f"{label}: the page closed, stopping", flush=True)
                    break
            else:
                await page.screenshot(path=out / f"{label}.png")
        finally:
            (out / f"{label}.json").write_text(
                json.dumps(
                    {"results": results, "attributes": checks.attributes}, indent=2
                )
            )


def write_report(out, labels, transports, only):
    runs = {
        label: json.loads((out / f"{label}.json").read_text())
        for label in labels
        if (out / f"{label}.json").exists()
    }
    lines = []
    for transport in transports:
        title = {
            "library": "Library requests (what users get)",
            "page": "TikTok page requests (endpoint code only)",
            "retry": "Library requests, second try",
        }[transport]
        lines += [f"### {title}", "", "| Check | " + " | ".join(labels) + " |"]
        lines += ["| --- " * (len(labels) + 1) + "|"]
        worse, unproven = [], []
        for name in only:
            cells = [
                runs.get(label, {})
                .get("results", {})
                .get(f"{transport}/{name}", "did not run")
                for label in labels
            ]
            lines.append(f"| `{name}` | " + " | ".join(cells) + " |")
            passed = [cell.startswith("ok") for cell in cells]
            if not any(passed):
                unproven.append(f"`{name}`")
            elif not passed[-1]:
                worse.append(f"`{name}`")
        lines.append("")
        if worse:
            lines += [f"**Worse on {list(labels)[-1]}:** {', '.join(worse)}", ""]
        if unproven:
            lines += [
                f"**Not ok on any version, proves nothing:** {', '.join(unproven)}",
                "",
            ]
    attributes = {}
    for run in runs.values():
        for kind, keys in run["attributes"].items():
            if keys:
                attributes.setdefault(kind, {}).update(keys)
    lines += ["### Attributes seen in raw data", ""]
    for kind, keys in sorted(attributes.items()):
        listed = ", ".join(f"`{key}` {keys[key]}" for key in sorted(keys))
        lines.append(f"- **{kind}**: {listed}")
    report = out / "report.md"
    report.write_text("\n".join(lines) + "\n")
    print(report)


def describe_checkout(code):
    def git(*command):
        return subprocess.check_output(["git", "-C", code, *command], text=True).strip()

    if git("status", "--porcelain", "--", "TikTokApi", "pyproject.toml"):
        raise SystemExit(
            "commit the library changes first, the run file names a commit"
        )
    project = (Path(code) / "pyproject.toml").read_text()
    version = re.search('^version = "([^"]+)"', project, re.M)
    return {"sha": git("rev-parse", "HEAD"), "version": version[1]}


def write_run_file(folder, checkout, started, raw, only):
    checked_at = started.strftime(TIME_FORMAT)
    run_id = f"{checked_at.replace(':', '-')}-{CONNECTION}"
    results = json.loads(raw.read_text())["results"] if raw.exists() else {}
    run = {
        "run_id": run_id,
        **checkout,
        "checked_at": checked_at,
        "connection": CONNECTION,
        "results": {name: public_status(name, results) for name in only},
    }
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / f"{run_id}.json", "x") as file:
        file.write(json.dumps(run, indent=2) + "\n")
    print(file.name)


def labelled_path(text):
    label, path = text.split("=", 1)
    if "/" in label:
        raise argparse.ArgumentTypeError("a label cannot contain /")
    return label, path


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--code",
        action="append",
        required=True,
        type=labelled_path,
        metavar="LABEL=PATH",
        help="a checkout to test, repeat to compare versions",
    )
    parser.add_argument("--out", type=Path, help="new folder for the report")
    parser.add_argument(
        "--only",
        nargs="+",
        choices=CHECKS,
        default=CHECKS,
        metavar="CHECK",
        help=", ".join(CHECKS),
    )
    parser.add_argument(
        "--transport", choices=["library", "page", "both"], default="both"
    )
    parser.add_argument(
        "--unattended",
        type=Path,
        metavar="RUNS",
        help="never wait for a person, and add a run file to this folder",
    )
    parser.add_argument("--profile", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.unattended and (len(args.code) > 1 or args.transport != "both"):
        parser.error("--unattended takes one --code and no --transport")
    return args


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    args = parse_args()
    versions = dict(args.code)
    if len(versions) < len(args.code):
        raise SystemExit("each --code needs its own label")
    transports = ["library", "page"] if args.transport == "both" else [args.transport]
    if args.unattended:
        transports.append("retry")

    if args.profile:
        [(label, code)] = versions.items()
        asyncio.run(
            run_version(
                code,
                args.profile,
                args.out,
                label,
                transports,
                args.only,
                unattended=args.unattended is not None,
            )
        )
        return

    if args.unattended:
        [(label, code)] = versions.items()
        checkout = describe_checkout(code)
        args.only = available(code, args.only)
        if not args.only:
            raise SystemExit("this version has none of these features")
        started = datetime.now(timezone.utc)
    if args.out:
        args.out.mkdir(parents=True)
    out = (args.out or Path(tempfile.mkdtemp(prefix="verify-live-"))).resolve()
    profiles = Path(tempfile.mkdtemp(prefix="verify-live-profiles-"))
    runs = []
    try:
        for label, code in versions.items():
            command = [sys.executable, __file__, "--profile", str(profiles / label)]
            command += ["--code", f"{label}={Path(code).resolve()}"]
            command += ["--out", str(out), "--transport", args.transport]
            if args.unattended:
                command += ["--unattended", str(args.unattended)]
            runs.append(subprocess.Popen([*command, "--only", *args.only]))
        deadline = time.monotonic() + RUN_TIMEOUT
        for run in runs:
            run.wait(max(0, deadline - time.monotonic()))
    except subprocess.TimeoutExpired:
        print(f"stopped after {RUN_TIMEOUT}s", flush=True)
    finally:
        for run in runs:
            run.terminate()
        for run in runs:
            try:
                run.wait(5)
            except subprocess.TimeoutExpired:
                run.kill()
                run.wait()
        cleanup_deadline = time.monotonic() + 10
        while profiles.exists() and time.monotonic() < cleanup_deadline:
            shutil.rmtree(profiles, ignore_errors=True)
            time.sleep(0.5)
    write_report(out, versions, transports, args.only)
    if args.unattended:
        raw = out / f"{label}.json"
        write_run_file(args.unattended, checkout, started, raw, args.only)


if __name__ == "__main__":
    main()
