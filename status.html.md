# Is TikTokApi working today?

Saved results from 2026-12-31 23:23 UTC, TikTokApi 7.5.0: 17 of 17 features working. Newer results may be at https://raw.githubusercontent.com/davidteather/TikTok-Api/status/latest.json

| Feature | Status | Checked |
| --- | --- | --- |
| `comment.replies` | Working | 2026-12-31 23:23 UTC |
| `hashtag.info` | Working | 2026-12-31 23:23 UTC |
| `hashtag.videos` | Working | 2026-12-31 23:23 UTC |
| `playlist.info` | Working | 2026-12-31 23:23 UTC |
| `playlist.videos` | Working | 2026-12-31 23:23 UTC |
| `search.users` | Working | 2026-12-31 23:23 UTC |
| `sound.info` | Working | 2026-12-31 23:23 UTC |
| `sound.videos` | Working | 2026-12-31 23:23 UTC |
| `trending.videos` | Working | 2026-12-31 23:23 UTC |
| `user.info` | Working | 2026-12-31 23:23 UTC |
| `user.liked` | Working | 2026-12-31 23:23 UTC |
| `user.playlists` | Working | 2026-12-31 23:23 UTC |
| `user.videos` | Working | 2026-12-31 23:23 UTC |
| `video.bytes` | Working | 2026-12-31 23:23 UTC |
| `video.comments` | Working | 2026-12-31 23:23 UTC |
| `video.info` | Working | 2026-12-31 23:23 UTC |
| `video.related_videos` | Working | 2026-12-31 23:23 UTC |

## What each status means

- **Working**: the library got data back.
- **Flaky**: the first try failed and the second worked. You may need to retry.
- **Broken**: the library failed or returned the wrong data when TikTok had it. It probably needs a fix. Look for the feature's name in the [open issues](https://github.com/davidteather/TikTok-Api/issues).
- **Blocked**: TikTok showed a captcha, or sent nothing back both with the library and without it. TikTok may be refusing the connection we check from, so yours may work, or the library may be the cause. Another connection can help, such as [Webshare proxies (affiliate link)](https://go.dteather.com/webshare?src=tiktokapi&placement=status-page).
- **Unknown**: the check did not finish, or could not tell what went wrong.
- **Out of date**: the last check is more than 4 days old, so it may no longer be true.
- **No check**: nothing was checked on that day.

Every check from the "since" date on gave the same status. The problem may have started a few days before that date.

## How it is checked

Every 3 days, a script asks TikTok for a small amount of public data with each feature of the latest release, from one home connection and without logging in. A failed check is tried once more. A status changes here only after two checks in a row agree, so a single failed check is not shown, and a new problem can take up to 6 days to appear.

TikTok treats networks differently and often refuses servers, so your results can differ. If your call fails or returns nothing, see [Troubleshooting](troubleshooting.html.md) before you open an issue.
