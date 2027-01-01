# Sessions

A session is one browser tab that sends your requests. Create them once, then reuse them:

```python
async with TikTokApi() as api:
    await api.create_sessions(num_sessions=1, sleep_after=3)
```

## Common options

| Option           | Default      | What it does                                                                                                                                                                                                                                                                                                                                                                                       |
|------------------|--------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `num_sessions`   | `5`          | How many tabs to open. Start with 1 while testing.                                                                                                                                                                                                                                                                                                                                                 |
| `ms_tokens`      | none         | Optional [token](ms-token.html.md) to start with, or a list of them.                                                                                                                                                                                                                                                                                                    |
| `headless`       | `True`       | Set to `False` to see the browser. A server without a screen needs `xvfb-run python your_script.py`.                                                                                                                                                                                                                                                                                               |
| `browser`        | `"chromium"` | Or `"firefox"` or `"webkit"`, which TikTok refused more often in live tests. Install them with `python -m playwright install firefox webkit`.                                                                                                                                                                                                                                                      |
| `sleep_after`    | `1`          | Seconds to wait for TikTok to set a token when you didn't pass one.                                                                                                                                                                                                                                                                                                                                |
| `timeout`        | `30000`      | The longest wait, in milliseconds, for TikTok's page to go quiet after it opens. After that the session starts anyway if the page responds, or raises a `TimeoutError`. Opening the page has its own 30 second limit, and a longer `timeout` extends it unless you use your own page or context factory. `0` means no limit. See [Timeouts](troubleshooting.html.md#timeouts). |
| `proxy_provider` | none         | See [Proxies](proxies.html.md).                                                                                                                                                                                                                                                                                                                                        |

The [`create_sessions` reference](TikTokApi.html.md#TikTokApi.tiktok.TikTokApi.create_sessions) lists every option.

## Use several sessions

Each request picks a session at random. To choose one yourself, pass `session_index` to any method that makes a request:

```python
data = await api.user(username="therock").info(session_index=0)
```

By default, `create_sessions` fails if any session fails. It raises the first error once the other sessions have finished opening or failed. Sessions that did open stay usable, so call `close_sessions` first if you want to start over. To keep going with the ones that worked:

```python
await api.create_sessions(
    num_sessions=5,
    allow_partial_sessions=True,
    min_sessions=2,
)
```

## When a session dies

If a session's page, context or browser closes or crashes, the library opens a replacement at the same `session_index`, using the settings from your last `create_sessions` call. It restarts the browser first if that died too. While other sessions still work, requests keep using them. After three failed attempts the session is dropped. Cookies you added yourself with `set_session_cookies` are not copied.

A session is not replaced when TikTok blocks it, shows a captcha or sends an empty response. A request that fails for a reason such as a network error still closes its session for good, so use more than one session for long jobs. When none are left, clean up and start again:

```python
await api.close_sessions()
await api.create_sessions(num_sessions=5, sleep_after=3)
```

If you pass `browser_context_factory`, all sessions share one context and its cookies, so they all send the last `ms_token` added. A dead page is replaced in the same context, and your factory is called again only if the whole context closed. If the browser behind it is still running, reuse it in your factory, or each call starts one more. Before `close_sessions`, the library closes only its own pages and the ones your `page_factory` returned. If your `page_factory` can fail after it opens a page, close that page yourself:

```python
async def page_factory(context):
    page = await context.new_page()
    try:
        await page.goto("https://www.tiktok.com")
    except Exception:
        await page.close()
        raise
    return page
```

If you close `session.page` yourself, give the session a new page before the next request and it stays in use. Otherwise it is replaced like any other dead session.

To never open replacements, pass `enable_session_recovery=False`. You can then use `await api.health_check()` to see which sessions are still alive. Nothing is opened after `close_sessions`.

Most programs need only one `TikTokApi()` with several sessions, and you can [give those sessions proxies](proxies.html.md). Several `TikTokApi()` objects in one program also work and stay separate: each has its own sessions, and everything it returns keeps using them. If you replace a closed `TikTokApi()` with a new one, create its objects again.

`User(...)` always uses the newest `TikTokApi()`, so call `api.user(...)` instead. To use your own class, set it on a subclass of `TikTokApi`. A method that calls `super().user(...)` also uses the newest one.

```python
class MyApi(TikTokApi):
    user = MyUser
```

## Clean up

`async with` closes everything for you. Without it, close the sessions yourself:

```python
api = TikTokApi()
try:
    await api.create_sessions(num_sessions=1)
finally:
    await api.close_sessions()
```

## See what is happening

```python
import logging

api = TikTokApi(logging_level=logging.INFO)
```
