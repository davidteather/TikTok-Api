---
name: verify-live
description: Check every TikTokApi endpoint against real TikTok in a visible, muted browser and produce a before/after table for a pull request. Use after changing anything in TikTokApi/, when TikTok seems to have changed, or when an issue says an endpoint is broken.
---

# Verify against live TikTok

Offline tests prove the code does what we think. This proves TikTok still agrees. It opens a real browser window, so a person should be nearby in case a captcha appears.

## Run it

From a virtual environment with `requirements.txt` installed and `python -m playwright install chromium` done:

```sh
git worktree add --detach ../tiktok-api-main origin/main
git worktree add --detach ../tiktok-api-release "$(git describe --tags --abbrev=0 origin/main)"
python .agents/skills/verify-live/scripts/verify_live.py --code release=../tiktok-api-release --code main=../tiktok-api-main --code branch=.
git worktree remove ../tiktok-api-main
git worktree remove ../tiktok-api-release
```

- Keep the release in the comparison. A bug that is already on `main` looks normal without it.
- Pass one `--code` to check a single version.
- `--only video_comments comment_replies` limits the checks. Each run makes real requests, so use it while iterating.
- `--transport library` or `--transport page` runs one path. The default runs both.
- Results go to a new temporary folder, or to `--out`, which must not exist yet. Keep them out of the repository.

## Read the result

`report.md` has one table for each request path:

| Path | What it proves |
| --- | --- |
| Library requests | What a user of the package gets today |
| TikTok page requests | The endpoint code handles real data, even when signing is broken. It skips `make_request`, so it never proves the library works for users. `video.info()` and `video.bytes()` never use `make_request`, so their two rows test the same thing |

| Result | Meaning |
| --- | --- |
| `ok` | Exactly the number of items asked for |
| `over` | More items than `count`, a bug in the library |
| `short` | Fewer items than `count`. It can mean TikTok has no more, or refused with an error code. No items on one path only is a failure |
| `empty` | TikTok sent an empty body. If only the library path is empty, the problem is signing. If both are, TikTok is refusing this request, this browser or this network |
| `runaway` | The method kept asking for pages. The script stops a check after 10 requests |
| `leak` | `video.bytes()` changed the shared session headers |
| `timeout` | One request had no answer within a minute. `video.info()` and `video.bytes()` have only the 30 minute run limit |
| `error` | The method failed, sent the wrong id, got no usable data or returned items without a key field such as `user_id`. An exception has its traceback in the terminal |
| `did not run` | Setup failed, an earlier check closed the page, the captcha was not solved or the run reached its 30 minute limit. The terminal says which |

Versions run at the same time, each in its own window. Compare them within one run only. TikTok sends different page sizes from one request to the next, so a single `ok` on the old version does not mean the bug is gone.

`Worse on` lists checks that fail on the last version and passed on an earlier one. Rerun them with `--only`. If they fail again, the change broke them.

`Not ok on any version` lists checks that cannot show a regression. Never read them as already broken. Find an account, video or other input that works in a logged-out browser, put it in the script and run the check again.

`Attributes seen in raw data` lists each key TikTok returned and its type, never its value. If a useful key has no attribute on the model, suggest it in the pull request. Add it only when the change is about that model.

## Put it in a pull request

1. Paste the tables from `report.md` and say which checks were not run or not conclusive.
2. The report has no tokens, cookies, usernames or comment text. Terminal output can, so never paste it.
3. The `.png` files show whatever TikTok displayed, including other people. Look at them before sharing and crop if needed.
4. Upload images with `gh pr edit NUMBER --attach './image.png#What it shows'`, which needs `gh` 2.99.0 or later. Do not commit them.

## Roadblocks

The script handles these. When a new one appears, handle it in the script. If that is not possible, add a row here.

| Roadblock | What happens |
| --- | --- |
| Video audio | The browser always starts muted |
| Harmless popup | Closed with Skip, Not now, Maybe later, Decline optional cookies or Close |
| Birthday prompt | Left open. It has no skip button and requests work behind it. Never enter a made-up date |
| Login prompt | Closed with Skip. The library has no authenticated routes, so never log in |
| Captcha | The script waits 15 minutes for the person to solve it. Never solve it automatically |
| Rate limiting | Stop and try later with `--only`. Do not add retries or rotate addresses to get past it |

This handling belongs in the script. Do not move it into `TikTokApi/`.
