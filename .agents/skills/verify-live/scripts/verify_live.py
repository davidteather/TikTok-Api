from __future__ import annotations

import argparse
import asyncio
import inspect
import itertools
import json
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from urllib.parse import urlencode

from playwright.async_api import Error as PlaywrightError

VIDEO_URL = "https://www.tiktok.com/@davidteathercodes/video/7074717081563942186"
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


class EmptyBody(Exception):
    pass


class TooManyRequests(Exception):
    pass


async def clear_page(page):
    waited = 0
    while await page.locator(CAPTCHA).locator("visible=true").count():
        if waited == 0:
            print("\aCAPTCHA: solve it in the browser window", flush=True)
        if waited >= PERSON_TIMEOUT:
            raise SystemExit("nobody solved the captcha, stopping")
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
        data = await video.bytes()
        if data[4:8] != b"ftyp":
            return f"error: {len(data)} bytes that are not an mp4"
        if self.first_headers != (self.api.sessions[0].headers or {}):
            return "leak: mp4, but the session headers changed"
        return "ok: mp4, session headers unchanged"


CHECKS = [
    name
    for name, _ in inspect.getmembers(Checks, inspect.iscoroutinefunction)
    if not name.startswith("_")
]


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


async def run_version(code, profile, out, label, transports, only):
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
                await clear_page(page)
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
            for transport, name in itertools.product(transports, only):
                api.make_request = recorded(
                    library_request if transport == "library" else page_request
                )
                result = await run_check(checks, name)
                results[f"{transport}/{name}"] = result
                print(f"{label} {transport} {name}: {result}", flush=True)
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
    parser.add_argument("--profile", help=argparse.SUPPRESS)
    return parser.parse_args()


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    args = parse_args()
    versions = dict(args.code)
    if len(versions) < len(args.code):
        raise SystemExit("each --code needs its own label")
    transports = ["library", "page"] if args.transport == "both" else [args.transport]

    if args.profile:
        [(label, code)] = versions.items()
        asyncio.run(
            run_version(code, args.profile, args.out, label, transports, args.only)
        )
        return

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


if __name__ == "__main__":
    main()
