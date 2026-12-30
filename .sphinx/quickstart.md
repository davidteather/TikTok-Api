---
myst:
  html_meta:
    description: Run your first TikTokApi script and understand each line.
---

# Quick start

This prints five trending videos. [Install](install.md) the library first.

## Run a script

Save this as `trending.py` and run `python trending.py`.

```python
import asyncio

from TikTokApi import TikTokApi


async def main():
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1, sleep_after=3)

        async for video in api.trending.videos(count=5):
            print(video.id, video.author.username, video.stats)


asyncio.run(main())
```

You should see five lines, each with a video ID, a username and the video's stats. If you get `EmptyResponseException` instead, TikTok refused the request. See [Troubleshooting](troubleshooting.md#emptyresponseexception). If you get a `TimeoutError`, TikTok loaded too slowly. Run it again, or [give it more time](troubleshooting.md#timeouts).

## What each part does

`async def main()` and `await`
: Loading a page takes time. `await` waits for one step to finish, and in a script it only works inside an `async def` function.

`async with TikTokApi() as api`
: Closes the browser when the block ends, even if your code fails.

`create_sessions(...)`
: Opens the browser and loads TikTok. Do this once, before any request. See [Sessions](sessions.md). You don't need a token or an account, but you can [pass an `ms_token`](ms-token.md).

`async for`
: Methods that return many items fetch them page by page as you loop. A plain `for` can't wait for the next page, so it gives an error.

`count=5`
: The most items you get. You may get fewer if TikTok has no more.

`asyncio.run(main())`
: Starts `main()`. Without it, nothing runs.

## Use it in Jupyter

Notebooks already run an event loop, so `asyncio.run()` fails there. Define `main()` as above, then run:

```python
await main()
```

## Next steps

- [Read data](reading-data.md) from users, videos, comments and more
- Copy a full script from [Examples](examples.md)
- Look up a class in the [API reference](TikTokApi.api.rst)
