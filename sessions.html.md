# Sessions

A session is one browser tab that sends your requests. Create them once, then reuse them:

```python
async with TikTokApi() as api:
    await api.create_sessions(num_sessions=1, sleep_after=3)
```

## Common options

| Option           | Default      | What it does                                                                                                                                                                                                           |
|------------------|--------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `num_sessions`   | `5`          | How many tabs to open. Start with 1 while testing.                                                                                                                                                                     |
| `ms_tokens`      | none         | Optional [token](ms-token.html.md) to start with, or a list of them.                                                                                                                        |
| `headless`       | `True`       | Set to `False` to see the browser. A server without a screen needs `xvfb-run python your_script.py`.                                                                                                                   |
| `browser`        | `"chromium"` | Or `"firefox"` or `"webkit"`, which TikTok refused more often in live tests. Install them with `python -m playwright install firefox webkit`.                                                                          |
| `sleep_after`    | `1`          | Seconds to wait for TikTok to set a token when you didn't pass one.                                                                                                                                                    |
| `timeout`        | `30000`      | The longest wait, in milliseconds, for TikTok's page to go quiet after it opens. After that the session starts anyway if the page responds, or raises a `TimeoutError`. Opening the page always has a 30 second limit. |
| `proxy_provider` | none         | See [Proxies](proxies.html.md).                                                                                                                                                            |

The [`create_sessions` reference](TikTokApi.html.md#TikTokApi.tiktok.TikTokApi.create_sessions) lists every option.

## Use several sessions

Each request picks a session at random. To choose one yourself, pass `session_index` to any method that makes a request:

```python
data = await api.user(username="therock").info(session_index=0)
```

By default, `create_sessions` fails if any session fails. To keep going with the ones that worked:

```python
await api.create_sessions(
    num_sessions=5,
    allow_partial_sessions=True,
    min_sessions=2,
)
```

If a request breaks a session, the library closes it, uses another one and does not open a replacement. One failed request can be enough, so use more than one session for long jobs. When none are left, clean up and start again:

```python
await api.close_sessions()
await api.create_sessions(num_sessions=5, sleep_after=3)
```

Use one `TikTokApi()` at a time. A second one in the same process takes over the objects made by the first.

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
