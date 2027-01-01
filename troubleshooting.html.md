# Troubleshooting

Update first with `pip install --upgrade TikTokApi`. Then check the [status page](status.html.md) and find your error below.

## EmptyResponseException

> TikTok returned an empty response. They are detecting you're a bot

TikTok accepted the connection but sent nothing back. **This is usually not a mistake in your code.** Results vary between runs, networks and kinds of request. [#1324](https://github.com/davidteather/TikTok-Api/issues/1324) tracks it.

None of these is a sure fix, but they are worth trying in this order:

1. Check your version with `pip show TikTokApi`. In 7.3.8 and earlier, most requests come back empty, so upgrade if you have one of those.
2. Run the [trending script](quickstart.html.md). If it works and yours doesn't, TikTok is probably refusing that kind of request, and your setup is fine.
3. Use the default browser. WebKit failed more often than Chromium in live tests in December 2026.
4. Wait a few minutes and try again.
5. Try another network or a [proxy](proxies.html.md), especially on a server.
6. [Pass an `ms_token`](ms-token.html.md) from your own browser.

If you call `make_request()` yourself, check that the URL [ends in a slash](reading-data.html.md#call-other-endpoints).

To keep your script running when it happens:

```python
from TikTokApi.exceptions import EmptyResponseException

try:
    data = await api.user(username="therock").info()
except EmptyResponseException:
    print("TikTok refused this request")
```

The library does not retry empty responses. Wait minutes, not seconds, before you try again. Repeated requests can make it worse.

### A list stops with "5 empty pages in a row"

> TikTok sent 5 empty pages in a row but says there are more.

A list raises the same exception when TikTok stops sending items partway through. Version 7.4.1 and earlier can keep asking forever. Collect the items in a loop and you keep the ones you already have:

```python
videos = []
try:
    async for video in api.user(username="therock").videos(count=100):
        videos.append(video)
except EmptyResponseException as error:
    print(error)
```

A one-line `[video async for video in ...]` loses them, because the error comes before the list is saved.

## Executable doesn't exist

You may also see `Browser has no attribute`. Both mean the browser isn't installed. Run:

```sh
python -m playwright install chromium
```

## Async mistakes

| Message                                                      | Fix                                                                        |
|--------------------------------------------------------------|----------------------------------------------------------------------------|
| `'async_generator' object is not iterable`                   | Use `async for`, not `for`                                                 |
| `object async_generator can't be used in 'await' expression` | Remove `await` and use `async for`                                         |
| `coroutine ... was never awaited`                            | Add `await` before `info()`, `bytes()` or `create_sessions()`              |
| `asyncio.run() cannot be called from a running event loop`   | In a Jupyter notebook, use `await main()` instead of `asyncio.run(main())` |

## No sessions created, please create sessions first

You may also see `No valid sessions available`. Call `await api.create_sessions(...)` before anything else, including `api.video(url=...)` and `api.video.from_url()` (newer than 7.6.0).

If it worked earlier in the same run, your sessions broke and [could not be replaced](sessions.html.md#when-a-session-dies). Call `await api.close_sessions()`, then `create_sessions` again.

## "You must provide the video_id"

`comment.replies()` needs to know the video. Comments from `video.comments()` already do. If you build one yourself, pass `video_id`.

## Timeouts

A `TimeoutError` means TikTok's page loaded too slowly. It happens on and off, and it is usually not a mistake in your code. [#1054](https://github.com/davidteather/TikTok-Api/issues/1054) tracks it. Run your script again first.

If the error mentions `wait_for_load_state`, upgrade. Since 7.4.0, this only happens when the page is stuck, not when it is just slow.

If it mentions `Page.goto`, the page took too long to open. Allow more time with the [`timeout` setting](sessions.html.md#common-options), such as `timeout=60000` for 60 seconds. If you use your own `page_factory` or `browser_context_factory`, call `set_default_navigation_timeout(60000)` on the page or context it makes instead. Version 7.5.0 and earlier ignore the setting for the first `Page.goto`.

The `timeout` setting doesn't change `Failed to load tiktok after 5 attempts`. If either error keeps coming back, try another network.

To catch it in your code, use `from playwright.async_api import TimeoutError`.

## InvalidResponseException

> TikTok returned an error. This may not exist or may not be public.

The user, video, hashtag, sound or playlist probably doesn't exist, was removed or is private. Check it in your browser. If it's there, try again, because TikTok can send this for one that exists too. Version 7.3.8 and earlier raise a `KeyError` or return nothing instead.

```python
from TikTokApi.exceptions import InvalidResponseException

try:
    data = await api.user(username="therock").info()
except InvalidResponseException:
    print("This user doesn't exist or isn't public")
```

## You must call video.info() before video.bytes()

Call `await video.info()` first. See [Download a video](reading-data.html.md#download-a-video). Version 7.3.8 and earlier say `'Video' object has no attribute 'as_dict'`.

## The loop ends early or with no items

There may be nothing to return, such as a user with no videos or with [private likes](reading-data.html.md#users). Check in your browser.

For some hashtags, TikTok only shows a few videos to people who aren't logged in. In December 2026, `#funny` and `#comedy` returned at most 3 videos, while `#cooking` returned all 100 we asked for. Open `https://www.tiktok.com/tag/<name>` in a private browser window. If the page is short too, the library can't get more, so try a related hashtag.

If your browser shows more than the loop returned, wait a few minutes and run it again.

If the first page has no items, the list ends even if TikTok says there are more. Five empty pages in a row later on raise [an error]() instead.

## Still stuck?

Search the [open and closed issues](https://github.com/davidteather/TikTok-Api/issues?q=is%3Aissue), because the same problems come back when TikTok changes. If yours is new, [open an issue](https://github.com/davidteather/TikTok-Api/issues/new/choose) with your version, the full error and a short script. Leave out your `ms_token`, cookies and proxy password. You can also ask on [Discord](https://discord.gg/yyPhbfma6f).
