import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

pytestmark = pytest.mark.browser

REPO = Path(__file__).parents[1]
BUILD_STATUS = REPO / ".agents/skills/verify-live/scripts/build_status.py"
RAW_URL = "https://raw.githubusercontent.com/davidteather/TikTok-Api/status/"
NOW = datetime.now(timezone.utc).replace(second=0, microsecond=0)


def iso(hours_ago):
    return f"{NOW - timedelta(hours=hours_ago):%Y-%m-%dT%H:%M:%SZ}"


def readable(hours_ago):
    return f"{NOW - timedelta(hours=hours_ago):%Y-%m-%d %H:%M} UTC"


def published(hours_ago=1, version="9.9.9", **statuses):
    checked_at = iso(hours_ago)
    return {
        "latest": {
            "run_id": "x",
            "sha": "b" * 40,
            "version": version,
            "checked_at": checked_at,
            "connection": "home",
            "results": {
                check: {"status": status, "checked_at": checked_at}
                for check, status in statuses.items()
            },
        },
        "history": {
            "results": {
                check: {checked_at[:10]: status} for check, status in statuses.items()
            }
        },
    }


def build_docs(folder, status_dir):
    env = {k: v for k, v in os.environ.items() if k != "STATUS_DIR"}
    if status_dir:
        env["STATUS_DIR"] = str(status_dir)
    command = ["make", "html", f"BUILDDIR={folder}"]
    command.append(f"SPHINXBUILD={sys.executable} -m sphinx")
    subprocess.run(command, cwd=REPO / ".sphinx", env=env, check=True)
    return folder / "html"


@pytest.fixture(scope="session")
def built_docs(tmp_path_factory):
    status = tmp_path_factory.mktemp("status")
    (status / "runs").mkdir()
    checked_at = iso(20)
    run_id = f"{checked_at.replace(':', '-')}-home"
    run = {
        "run_id": run_id,
        "sha": "a" * 40,
        "version": "1.1.1",
        "checked_at": checked_at,
        "connection": "home",
        "results": {"user_info": "working", "user_videos": "blocked"},
    }
    (status / "runs" / f"{run_id}.json").write_text(json.dumps(run))
    subprocess.run([sys.executable, BUILD_STATUS, status], check=True)
    return {
        "saved": build_docs(tmp_path_factory.mktemp("saved"), status),
        "empty": build_docs(tmp_path_factory.mktemp("empty"), None),
    }


@pytest.fixture(scope="session")
def sites(built_docs):
    servers = {}
    for name, folder in built_docs.items():
        handler = functools.partial(
            http.server.SimpleHTTPRequestHandler, directory=folder
        )
        servers[name] = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=servers[name].serve_forever, daemon=True).start()
    yield {
        name: f"http://127.0.0.1:{server.server_port}/"
        for name, server in servers.items()
    }
    for server in servers.values():
        server.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def open_page(browser, sites):
    contexts, errors = [], []

    def open_page(answer, site="saved", width=1280, **options):
        context = browser.new_context(
            viewport={"width": width, "height": 900}, **options
        )
        contexts.append(context)
        requested = []

        def reply(route):
            requested.append(route.request.url)
            name = route.request.url[len(RAW_URL) :].split(".")[0]
            if isinstance(answer, dict):
                headers = {"access-control-allow-origin": "*"}
                route.fulfill(body=json.dumps(answer[name]), headers=headers)
            elif answer == "abort":
                route.abort()
            else:
                headers = {"access-control-allow-origin": "*"}
                route.fulfill(status=answer[0], body=answer[1], headers=headers)

        context.route(f"{RAW_URL}**", reply)
        page = context.new_page()
        page.on("pageerror", errors.append)
        page.goto(f"{sites[site]}status.html", wait_until="networkidle")
        if options.get("java_script_enabled", True):
            assert sorted(requested) == [
                f"{RAW_URL}history.json",
                f"{RAW_URL}latest.json",
            ]
        return page

    yield open_page
    for context in contexts:
        context.close()
    assert errors == []


def rows(page):
    return {
        row.locator("td").nth(0).inner_text(): row.locator("td").nth(1).inner_text()
        for row in page.locator("#tiktokapi-status tbody tr").all()
    }


def summary(page):
    return page.locator(".status-summary").inner_text()


def words(texts):
    return {check: re.sub(r"^\W+\s*", "", text) for check, text in texts.items()}


def test_fresh_results_replace_the_saved_copy(open_page):
    page = open_page(published(user_info="flaky", video_info="working"))
    assert words(rows(page)) == {"user.info": "Flaky", "video.info": "Working"}
    status = page.locator("#tiktokapi-status")
    expect(status).to_contain_text(f"TikTokApi 9.9.9, last checked {readable(1)}")
    expect(status).not_to_contain_text("1.1.1")
    expect(page.locator(".status-note")).to_have_count(0)


def test_all_five_statuses_have_text_and_only_broken_links_to_issues(open_page):
    page = open_page(
        published(
            trending_videos="working",
            user_liked="flaky",
            video_related_videos="broken",
            user_videos="blocked",
            sound_info="unknown",
        )
    )
    assert words(rows(page)) == {
        "trending.videos": "Working",
        "user.liked": "Flaky",
        "video.related_videos": "Broken",
        "user.videos": "Blocked",
        "sound.info": "Unknown",
    }
    assert summary(page) == (
        "1 of 5 features working, 1 broken, 1 blocked, 1 flaky, 1 unknown"
    )
    [link] = page.locator("#tiktokapi-status a").all()
    assert link.get_attribute("href") == (
        "https://github.com/davidteather/TikTok-Api/issues"
        "?q=is%3Aissue%20is%3Aopen%20%22video.related_videos%22"
    )
    bars = page.locator(".status-bars")
    expect(bars.first).to_have_attribute(
        "aria-label", "Checks, newest first: Working 1"
    )
    assert bars.first.locator("span").count() == 30
    assert page.locator(".status-key > span").all_inner_texts() == [
        "Working",
        "Flaky",
        "Broken",
        "Blocked",
        "Unknown",
        "No check",
    ]


@pytest.mark.parametrize(
    "answer", ["abort", (404, "404: Not Found"), (200, "{"), (200, "null"), (200, "{}")]
)
def test_saved_copy_stays_when_the_results_cannot_be_used(open_page, answer):
    page = open_page(answer)
    day = NOW - timedelta(hours=20)
    assert words(rows(page)) == {
        "user.info": "Working",
        "user.videos": f"Blocked since {day:%b} {day.day}",
    }
    expect(page.locator(".status-note")).to_have_text(
        "Newer results could not be loaded. This copy was saved with the docs "
        f"and is from {readable(20)}."
    )


@pytest.mark.parametrize("hours, stale", [(95, False), (97, True)])
def test_results_go_out_of_date_after_four_days(open_page, hours, stale):
    page = open_page(published(hours, user_info="working", video_info="broken"))
    if not stale:
        assert summary(page) == "1 of 2 features working, 1 broken"
        expect(page.locator(".status-note")).to_have_count(0)
        return
    assert summary(page) == "0 of 2 features working, 2 out of date"
    assert words(rows(page)) == {
        "user.info": "Out of date, was Working",
        "video.info": "Out of date, was Broken",
    }
    expect(page.locator(".status-note")).to_contain_text("out of date")
    expect(page.locator("#tiktokapi-status .status-mark.is-working")).to_have_count(0)


def test_one_old_check_is_not_counted_with_fresh_ones(open_page):
    data = published(user_info="working", video_info="working")
    data["latest"]["results"]["video_info"]["checked_at"] = iso(97)
    page = open_page(data)
    assert summary(page) == "1 of 2 features working, 1 out of date"


def test_failing_statuses_say_since_when(open_page):
    data = published(
        user_info="broken",
        user_videos="blocked",
        user_liked="working",
        video_info="broken",
        video_bytes="unknown",
        sound_info="broken",
    )
    results = data["latest"]["results"]
    for entry in results.values():
        entry["since"] = "2026-12-29T23:59:00Z"
    results["video_info"]["checked_at"] = iso(97)
    results["video_bytes"]["since"] = "<b>soon</b>"
    del results["sound_info"]["since"]
    page = open_page(data, timezone_id="Asia/Tokyo")
    assert words(rows(page)) == {
        "user.info": "Broken since Dec 29",
        "user.videos": "Blocked since Dec 29",
        "user.liked": "Working",
        "video.info": "Out of date, was Broken",
        "video.bytes": "Unknown",
        "sound.info": "Broken",
    }


@pytest.mark.parametrize("status", ["great", "constructor", "", None, 5])
def test_unrecognized_status_is_unknown(open_page, status):
    page = open_page(published(user_info=status))
    assert words(rows(page)) == {"user.info": "Unknown"}
    assert summary(page) == "0 of 1 features working, 1 unknown"


def test_html_in_the_results_is_shown_as_text(open_page):
    attack = '<img src=x onerror="window.attacked = true">'
    page = open_page(published(version=attack, **{attack: attack, "user_info": attack}))
    expect(page.locator("#tiktokapi-status")).to_contain_text(attack)
    assert page.locator("#tiktokapi-status img").count() == 0
    assert page.evaluate("window.attacked") is None


@pytest.mark.parametrize("width", [390, 1280])
def test_page_does_not_scroll_sideways(open_page, width):
    statuses = ["working", "flaky", "broken", "blocked", "unknown"]
    checks = ["comment_replies", "hashtag_videos", "video_related_videos"]
    checks += ["playlist_videos", "video_comments"]
    page = open_page(published(**dict(zip(checks, statuses, strict=True))), width=width)
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    for row in page.locator("#tiktokapi-status tbody tr").all():
        box = row.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= width


def test_history_puts_the_newest_day_on_the_right(open_page):
    data = published(user_info="broken")
    data["history"]["results"]["user_info"][iso(49)[:10]] = "flaky"
    bars = open_page(data).locator(".status-bars")
    expect(bars.locator("span").last).to_have_class("status-bar is-broken")
    expect(bars.locator(".is-flaky")).to_have_attribute(
        "title", f"{iso(49)[:10]}: Flaky"
    )
    expect(bars).to_have_attribute(
        "aria-label", "Checks, newest first: Broken 1, Flaky 1"
    )


def test_html_in_the_saved_results_is_escaped(monkeypatch):
    monkeypatch.syspath_prepend(REPO / ".sphinx")
    from status_page import saved_table

    attack = "<img src=x>"
    entry = {"status": "broken", "checked_at": attack, "since": attack}
    latest = {"checked_at": attack, "version": attack, "results": {attack: entry}}
    html, _ = saved_table(latest)
    assert "<img" not in html


def test_docs_without_results_show_live_ones(open_page):
    page = open_page(published(user_info="working"), site="empty")
    assert words(rows(page)) == {"user.info": "Working"}


@pytest.mark.parametrize(
    "answer, text",
    [
        ((404, "404: Not Found"), "No results yet"),
        ((500, ""), "The results could not be loaded. Try again later."),
        ("abort", "The results could not be loaded. Try again later."),
    ],
)
def test_docs_without_results_say_so_when_nothing_loads(open_page, answer, text):
    page = open_page(answer, site="empty")
    expect(page.locator("#tiktokapi-status")).to_have_text(text)


@pytest.mark.parametrize("name", ["status.html.md", "llms-full.txt"])
def test_markdown_copies_include_the_saved_results(built_docs, name):
    saved = (built_docs["saved"] / name).read_text()
    summary = "TikTokApi 1.1.1: 1 of 2 features working."
    assert f"Saved results from {readable(20)}, {summary}" in saved
    assert f"| `user.info` | Working | {readable(20)} |" in saved
    assert f"| `user.videos` | Blocked since {iso(20)[:10]} | {readable(20)} |" in saved
    empty = (built_docs["empty"] / name).read_text()
    assert "No results are saved in this copy of the docs." in empty


def test_saved_copy_is_readable_without_javascript(open_page):
    page = open_page("abort", java_script_enabled=False)
    assert rows(page) == {
        "user.info": "Working",
        "user.videos": f"Blocked since {iso(20)[:10]}",
    }
    expect(page.locator("#tiktokapi-status")).to_contain_text(
        f"Saved results from {readable(20)}, TikTokApi 1.1.1: 1 of 2"
    )


def test_page_is_first_in_the_menu_and_labels_the_affiliate_link(open_page):
    page = open_page("abort")
    title = "Is TikTokApi working?"
    assert page.locator("h1").inner_text().startswith(title)
    assert page.locator(".toctree-l1 > a").first.inner_text() == "Status"
    link = page.get_by_role("link", name="affiliate link")
    assert link.get_attribute("href") == (
        "https://go.dteather.com/webshare?src=tiktokapi&placement=status-page"
    )


def test_every_question_has_a_link_that_opens_it_without_javascript(browser, sites):
    source = (REPO / ".sphinx/faq.md").read_text()
    questions = re.findall(r"^\((.+)\)=\n### (.+)", source, re.M)
    assert len(questions) == source.count("\n### ") > 0
    for label, question in questions:
        page = browser.new_page(java_script_enabled=False)
        page.goto(f"{sites['empty']}faq.html#{label}", wait_until="domcontentloaded")
        expect(page.locator("details")).to_have_count(len(questions))
        opened = page.locator("details[open]")
        expect(opened.locator("summary")).to_have_text(question)
        expect(opened.locator(f"#{label}")).to_be_in_viewport()
        page.close()


@pytest.mark.parametrize("name", ["faq.md", "faq.html.md", "llms-full.txt"])
def test_markdown_copies_have_every_question_and_answer(built_docs, name):
    source = (REPO / ".sphinx/faq.md").read_text().split("\n# ")[1]
    copy = (built_docs["empty"] / name).read_text()
    assert "]()" not in copy
    source, copy = (re.sub(r"\]\(\S+\)", "]", text) for text in (source, copy))
    lines = [line for line in source.splitlines() if not re.search(r"\)=$|^\|", line)]
    assert [line for line in lines if line not in copy] == []
    codes = re.findall(r"^\| (`\d+`)", source, re.M)
    assert [code for code in codes if f"| {code}" not in copy] == []
