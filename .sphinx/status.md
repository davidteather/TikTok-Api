---
myst:
  html_meta:
    description: See which TikTokApi features work against TikTok today, and what to do when one is broken or blocked.
---

# Is TikTokApi working today?

```{status-page}
```

## What each status means

- **Working**: the library got the data it asked for.
- **Flaky**: the first try failed and the second worked. Expect to retry too.
- **Broken**: the library failed or returned the wrong data when TikTok had it. It probably needs a fix, and the word Broken in the table is a link to open issues about it.
- **Blocked**: TikTok showed a captcha, or sent nothing to the library or to a direct request from its page. TikTok is often refusing our connection, and it may work from another network, but the library can be at fault too. Another connection can help, such as [Webshare proxies (affiliate link)](https://go.dteather.com/webshare?src=tiktokapi&placement=status-page).
- **Unknown**: the check did not finish, or could not tell what went wrong.
- **Out of date**: the last check is more than 48 hours old, so it says nothing about today.
- **No check**: nothing was checked on that day.

## How it is checked

A script asks TikTok for a small amount of public data with each feature, from one home connection and without logging in. A failed check is tried once more. A status changes here only after two checks in a row agree, so a new problem can take one extra check to appear.

TikTok treats networks differently, so your results can differ. If your call fails and this page says Working, see [Troubleshooting](troubleshooting.md).
