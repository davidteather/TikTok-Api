# AGENTS.md

Rules for every coding agent working in this repository.

## What this is

TikTok-Api is an unofficial Python wrapper for TikTok.com, published on PyPI as `TikTokApi`. It drives a Playwright browser and makes requests from inside the page. It supports Python 3.10 and later.

## Boundaries

- The library is read-only. Do not add posting, login or other authenticated routes.
- Do not add captcha solving.
- Detection evasion, such as hiding headless mode, is allowed when public data needs it. Keep it small and show with a live before/after test that it helps.
- Proxy selection and formatting belong in the `proxyproviders` package, not here.
- Do not merge, tag or release. A maintainer does that.
- Never commit or paste an `ms_token`, cookie, proxy credential, browser profile or local path. This includes pull requests and issues.

## Where things are

| Path | What it holds |
| --- | --- |
| `TikTokApi/tiktok.py` | Sessions, request signing and `make_request` |
| `TikTokApi/api/` | One class for each kind of object. They call `make_request`, except for video URLs, `Video.info()` and `Video.bytes()`, which connect outside the browser |
| `TikTokApi/helpers.py` | URL, cookie and paging helpers, and the decorator that adds `details` and `image_urls` |
| `TikTokApi/models.py` | Pydantic models behind `details`. Fields keep TikTok's names, in snake_case. Pydantic is optional, so nothing else may import this file when `TikTokApi` is imported |
| `TikTokApi/_secrets.py` | Hides tokens, proxies, cookies and settings in errors and logs |
| `TikTokApi/_bound.py` | Lets the classes each `TikTokApi()` makes for itself be copied and pickled. It must not import `tiktok.py`, or unclosed instances are never reported at exit |
| `tests/unit/` | Offline tests that use canned responses |
| `tests/test_*.py` | Mostly live tests, marked `live` |
| `tests/test_status_page.py` | Browser tests for the status page and the FAQ, marked `browser` |
| `.sphinx/` | The documentation site. Guides are Markdown, the API reference is built from docstrings and Examples includes `examples/`. In `faq.md`, every `###` question is collapsed and the label above it is its link, so keep the label |
| `.sphinx/status.md`, `.sphinx/status_page.py`, `.sphinx/_static/status.*` | The status page. It shows results from the `status` branch, which the `verify-live` skill explains |
| `.agents/skills/` | Skills. `.claude/skills` links here |

The version is in `pyproject.toml`, `.sphinx/conf.py` and `CITATION.cff`. Change them together, and only for a release.

## Test

```sh
uv sync
uv run pytest
uv run ruff check --fix .
uv run ruff format .
uv run ty check
```

- CI fails on any ruff or ty finding. Fix it rather than ignoring it.
- `uv run pytest` runs the offline tests. They need no network, browser or token.
- `uv run --group docs pytest -m browser` builds the docs and tests the status page and the FAQ in Chromium, without TikTok. It needs Python 3.13. Run it after changing either page.
- `ms_token=... uv run pytest -m live` runs the live tests. They can fail because of TikTok rather than the code.
- A bug fix comes with an offline test that fails without the fix.
- After changing anything in `TikTokApi/`, use the `verify-live` skill and put its table in the pull request.
- Never say something works against TikTok when it was only tested offline.

## Change

- Make the smallest correct change. Leave unrelated code alone.
- Public method signatures, `as_dict` and yielded types are used by many people. Say so in the pull request when one changes.
- `count` is a hard cap in every method that takes it. `cursor` is TikTok's own value, not always an offset.
- Dependency ranges are in `pyproject.toml`. Run `uv lock` after changing them or the version, and commit `uv.lock`.
- When you hit a roadblock that the next person will hit too, fix it in the script or skill that ran into it.
