# Troubleshooting

Update first with `pip install --upgrade TikTokApi`. Then find your error below.

## EmptyResponseException

> TikTok returned an empty response. They are detecting you're a bot

TikTok accepted the connection but sent nothing back. **This is usually not a mistake in your code.** Results vary between runs, networks and kinds of request. [#1324](https://github.com/davidteather/TikTok-Api/issues/1324) tracks it.

None of these is a sure fix, but they are worth trying in this order:

1. Check your version with `pip show TikTokApi`. In 7.3.8 and earlier, most requests come back empty, so upgrade if you have one of those.
2. Run the [trending script](quickstart.html.md). If it works and yours doesn't, TikTok is probably refusing that kind of request, and your setup is fine.
3. Use the default browser. The error message suggests `browser="webkit"`, but WebKit failed more often than Chromium in live tests in December 2026.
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

You may also see `No valid sessions available`. Call `await api.create_sessions(...)` before anything else, including `api.video(url=...)`.

If it worked earlier in the same run, your sessions broke and were closed. Call `await api.close_sessions()`, then `create_sessions` again.

## "You must provide the video_id"

`comment.replies()` needs to know the video. Comments from `video.comments()` already do. If you build one yourself, pass `video_id`.

## Timeouts

A `TimeoutError` means TikTok's page loaded too slowly. It happens on and off, and it is usually not a mistake in your code. [#1054](https://github.com/davidteather/TikTok-Api/issues/1054) tracks it. Run your script again first.

If the error mentions `wait_for_load_state`, give the page 90 seconds instead of 30. Add `timeout=90000` to the `create_sessions` line you already have:

```python
await api.create_sessions(timeout=90000, num_sessions=1, sleep_after=3)
```

It can still time out, but less often. `timeout` doesn't change the other waits, such as the first `Page.goto` or `Failed to load tiktok after 5 attempts`. For those, or if it keeps failing, try another network.

To catch it in your code, use `from playwright.async_api import TimeoutError`.

## InvalidResponseException

> TikTok returned an error. This may not exist or may not be public.

The user, video, hashtag, sound or playlist probably doesn't exist, was removed or is private. Check it in your browser. Version 7.3.8 and earlier raise a `KeyError` or return nothing instead.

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

TikTok also sometimes sends no items, or only one, and says there are no more. This happens most often with hashtag videos. Run it again, because the next try may return a full list.

## Still stuck?

Search the [open and closed issues](https://github.com/davidteather/TikTok-Api/issues?q=is%3Aissue), because the same problems come back when TikTok changes. If yours is new, [open an issue](https://github.com/davidteather/TikTok-Api/issues/new/choose) with your version, the full error and a short script. Leave out your `ms_token`, cookies and proxy password. You can also ask on [Discord](https://discord.gg/yyPhbfma6f).
