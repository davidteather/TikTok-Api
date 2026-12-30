---
myst:
  html_meta:
    description: What ms_token is, how to copy it from your browser and how to pass it to TikTokApi.
---

# Get an ms_token

**This is optional.** Without a token, each session waits `sleep_after` seconds and uses the one TikTok gives its browser. Start with the [quick start](quickstart.md), and come back here if your requests return nothing.

`ms_token` is the value of a cookie named `msToken` that TikTok sets in every browser. You don't need a TikTok account to get one.

## Copy it from your browser

You need a computer for this. Phone browsers don't have developer tools.

1. Open [tiktok.com](https://www.tiktok.com) and scroll through a few videos.
2. Open the developer tools. Press `F12`, or `Cmd+Option+I` on a Mac.
3. Find the cookies for `https://www.tiktok.com`:
   - **Chrome or Edge:** Application, then Cookies
   - **Firefox:** Storage, then Cookies
   - **Safari:** Storage, then Cookies. Turn on developer features in Settings first.
4. Copy the value of `msToken`. If it is listed twice, use the one for `.tiktok.com`.

## Use it

Set it in your terminal:

```sh
export ms_token="paste-it-here"
```

On Windows PowerShell, use `$env:ms_token="paste-it-here"`.

Then pass it when you create sessions:

```python
import os

await api.create_sessions(
    ms_tokens=[os.environ["ms_token"]],
    num_sessions=1,
    sleep_after=3,
)
```

If you pass several tokens, each session picks one at random.

:::{warning}
Keep your token private. Don't commit it or paste it into an issue.
:::

## When to get a new one

Your token only starts the session. TikTok replaces it in the session's browser as you make requests, so you don't need to update it while your script runs. If a script that worked starts failing, follow the steps in [Troubleshooting](troubleshooting.md).

If [user search](api/search.rst) returns nothing, try a token from a browser that has already searched on TikTok.
