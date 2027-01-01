# Examples

Each script runs on its own. Save it and run it with `python`. The scripts use your [`ms_token`](ms-token.html.md) if you set one, but you don't need to. They all come from the [examples folder](https://github.com/davidteather/TikTok-Api/tree/main/examples).

## Trending videos

```python
import asyncio
import os

from TikTokApi import TikTokApi

ms_token = os.environ.get("ms_token", None)  # set your own ms_token


async def trending_videos():
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
        )
        async for video in api.trending.videos(count=30):
            print(video)
            print(video.as_dict)


if __name__ == "__main__":
    asyncio.run(trending_videos())
```

## A user's latest videos and comments

TikTok lists up to 3 pinned videos first, even old ones. This asks for 13 videos, sorts them by date and keeps 10.

```python
import asyncio
import os

from TikTokApi import TikTokApi
from TikTokApi.exceptions import TikTokException


async def latest_videos(username):
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[os.environ.get("ms_token")], num_sessions=1, sleep_after=3
        )

        videos = []
        try:
            async for video in api.user(username=username).videos(count=13):
                videos.append(video)
        except TikTokException as error:
            print(error)

        videos.sort(key=lambda video: video.create_time, reverse=True)
        for video in videos[:10]:
            print(video.id, video.create_time, int(video.stats["playCount"]))

        if not videos:
            print("TikTok returned no videos")
            return

        try:
            async for comment in videos[0].comments(count=20):
                print(comment.author.username, comment.likes_count, comment.text)
        except TikTokException as error:
            print(error)


if __name__ == "__main__":
    asyncio.run(latest_videos("therock"))
```

## User profile, videos and playlists

```python
import asyncio
import os

from TikTokApi import TikTokApi

ms_token = os.environ.get("ms_token", None)  # set your own ms_token


async def user_example():
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
        )
        user = api.user("therock")
        user_data = await user.info()
        print(user_data)

        async for video in user.videos(count=30):
            print(video)
            print(video.as_dict)

        async for playlist in user.playlists():
            print(playlist)


if __name__ == "__main__":
    asyncio.run(user_example())
```

## Video details and download

```python
import asyncio
import os

from TikTokApi import TikTokApi

ms_token = os.environ.get("ms_token", None)  # set your own ms_token


async def get_video_example():
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
        )
        video = api.video(
            url="https://www.tiktok.com/@davidteathercodes/video/7074717081563942186"
        )

        async for related_video in video.related_videos(count=10):
            print(related_video)
            print(related_video.as_dict)

        video_info = await video.info()  # is HTML request, so avoid using this too much
        print(video_info)
        video_bytes = await video.bytes()
        with open("video.mp4", "wb") as f:
            f.write(video_bytes)


if __name__ == "__main__":
    asyncio.run(get_video_example())
```

## Comments and replies

```python
import asyncio
import os

from TikTokApi import TikTokApi

video_id = 7248300636498890011
ms_token = os.environ.get("ms_token", None)  # set your own ms_token


async def get_comments():
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
        )
        video = api.video(id=video_id)
        async for comment in video.comments(count=30):
            print(comment.author.username, comment.text)
            async for reply in comment.replies(count=5):
                print("   ", reply.author.username, reply.text)


if __name__ == "__main__":
    asyncio.run(get_comments())
```

## Hashtag videos

```python
import asyncio
import os

from TikTokApi import TikTokApi

ms_token = os.environ.get("ms_token", None)  # set your own ms_token


async def get_hashtag_videos():
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
        )
        tag = api.hashtag(name="cooking")
        async for video in tag.videos(count=30):
            print(video)
            print(video.as_dict)


if __name__ == "__main__":
    asyncio.run(get_hashtag_videos())
```

## Sound videos

```python
import asyncio
import os

from TikTokApi import TikTokApi

ms_token = os.environ.get("ms_token", None)  # set your own ms_token
sound_id = "7016547803243022337"


async def sound_videos():
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
        )
        async for sound in api.sound(id=sound_id).videos(count=30):
            print(sound)
            print(sound.as_dict)


if __name__ == "__main__":
    asyncio.run(sound_videos())
```

## Playlists

```python
import asyncio
import os

from TikTokApi import TikTokApi

ms_token = os.environ.get("ms_token", None)  # set your own ms_token


async def user_example():
    async with TikTokApi() as api:
        await api.create_sessions(ms_tokens=[ms_token], num_sessions=1, sleep_after=3)
        user = api.user("therock")

        async for playlist in user.playlists(count=3):
            print(playlist)
            print(playlist.name)

            async for video in playlist.videos(count=3):
                print(video)
                print(video.id)


if __name__ == "__main__":
    asyncio.run(user_example())
```

## Search users

If this returns nothing, set an [`ms_token`](ms-token.html.md) from a browser that has already searched on TikTok.

```python
import asyncio
import os

from TikTokApi import TikTokApi

ms_token = os.environ.get("ms_token", None)  # set your own ms_token


async def search_users():
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
        )
        async for user in api.search.users("david teather", count=10):
            print(user)


if __name__ == "__main__":
    asyncio.run(search_users())
```

## Search videos by keyword

**This gets no videos.** TikTok asks for a login to search for videos, and TikTokApi can't log in. On January 1, 2027, without an `ms_token`, the script printed `Please login your account first`. Use a hashtag instead, such as [`api.hashtag(name="funnycats").videos()`](api/hashtag.html.md). The script still shows how to call an endpoint page by page with `make_request()`.

```python
import asyncio
import os

from TikTokApi import TikTokApi

ms_token = os.environ.get("ms_token", None)  # set your own ms_token


async def search_videos():
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
        )

        keyword = "funny cats"
        cursor = 0
        found = 0
        max_videos = 30

        search_url = "https://www.tiktok.com/api/search/item/full/"

        while found < max_videos:
            params = {
                "keyword": keyword,
                "count": 10,
                "cursor": cursor,
                "source": "search_video",
            }

            response = await api.make_request(url=search_url, params=params)
            if response.get("status_code"):
                print("TikTok returned an error:", response.get("status_msg"))
                break

            videos = response.get("item_list", [])
            for video in videos[: max_videos - found]:
                print(f"Description: {video.get('desc', 'N/A')}")
                print(f"Author: @{video.get('author', {}).get('uniqueId', 'N/A')}")
                print(f"Video ID: {video.get('id', 'N/A')}")
                print()
            found += len(videos)

            if not videos or not response.get("has_more", False):
                break
            cursor = response.get("cursor", 0)


if __name__ == "__main__":
    asyncio.run(search_videos())
```

## Proxies

See [Proxies](proxies.html.md), or the longer [proxy provider script](https://github.com/davidteather/TikTok-Api/blob/main/examples/proxy_provider_example.py).
