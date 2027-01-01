---
myst:
  html_meta:
    description: Read users, videos, comments, hashtags, sounds and playlists with TikTokApi, use the raw data and download videos.
---

# Read data

The snippets on this page need an open session. Put them where the comment is, or copy a complete script from [Examples](examples.md). In a notebook, replace the last line with `await main()`.

```python
import asyncio

from TikTokApi import TikTokApi


async def main():
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1, sleep_after=3)
        # snippets go here


asyncio.run(main())
```

## Users

```python
user = api.user(username="therock")
data = await user.info()

async for video in user.videos(count=30):
    print(video.id)

async for playlist in user.playlists(count=10):
    print(playlist.name)
```

Pinned videos come first, even old ones. To get the newest videos, [ask for 3 extra and sort by date](examples.md#a-users-latest-videos-and-comments).

`user.liked()` needs an account with public likes. Most accounts keep them private, which gives no videos. They are public when `data["userInfo"]["user"]["openFavorite"]` is true.

## Videos and comments

```python
video = api.video(url="https://www.tiktok.com/@davidteathercodes/video/7074717081563942186")
data = await video.info()

async for comment in video.comments(count=30):
    print(comment.author.username, comment.text)

    async for reply in comment.replies(count=5):
        print("  ", reply.text)
```

Create sessions before you call `api.video(url=...)`, because it uses one to look up the ID. Your other tasks wait during that lookup. `await api.video.from_url(url)` gives the same video without holding them up, but `await video.info()` still makes them wait. Version 7.6.0 and earlier do not have `from_url`. Both accept links that redirect, such as `https://m.tiktok.com/v/...`.

## Download a video

```python
video = api.video(url="https://www.tiktok.com/@davidteathercodes/video/7074717081563942186")
await video.info()

with open("video.mp4", "wb") as f:
    f.write(await video.bytes())
```

`bytes()` needs the video's data, so call `info()` first. You can skip that for videos you got from another method, such as `user.videos()`.

## Download a slideshow

Photo posts are videos without a video file. Their images are in `image_urls`, in order:

```python
import requests

post = api.video(url="https://www.tiktok.com/@nasa/photo/7666116075708239117")
await post.info()

for number, image_url in enumerate(post.image_urls, 1):
    with open(f"{number}.jpg", "wb") as f:
        f.write(requests.get(image_url).content)
```

`image_urls` is empty for a normal video, and until you call `info()` on a video you made from a link. You can skip `info()` for posts you got from another method. `bytes()` fails on a photo post, so check `image_urls` first. The music is at `post.as_dict["music"]["playUrl"]`.

Version 7.6.0 and earlier do not have `image_urls`, and `api.video(url=...)` raises a `TypeError` for a `/photo/` link.

## Hashtags, sounds and playlists

```python
async for video in api.hashtag(name="cooking").videos(count=30):
    print(video.id)

async for video in api.sound(id="7016547803243022337").videos(count=30):
    print(video.id)

async for video in api.playlist(id="7426714779919797038").videos(count=30):
    print(video.id)
```

## Get every field

Attributes like `video.stats` cover the common fields. Users you get from a search, a video or a comment have only basic fields until you call `await user.info()`. Everything TikTok sent for an item is in its `as_dict`:

```python
print(video.as_dict["desc"])
```

Here is [an example of a full video](https://gist.github.com/davidteather/7c30780bbc30772ba11ec9e0b909e99d). TikTok changes these fields without notice, so use `.get()` for fields that might be missing.

`video.stats` has `playCount`, `diggCount` (likes), `commentCount`, `shareCount` and `collectCount` (saves). The values can be text, so convert them with `int()`.

(typed-fields)=
## Typed fields

Users, videos, sounds, hashtags, comments and playlists have `details`, the main fields with fixed names and types. Version 7.6.0 and earlier do not have them. They need Pydantic 2.5 or later, which this adds:

```sh
pip install "TikTokApi[models]"
```

```python
user = api.user("therock")
await user.info()

details = user.details
print(details.nickname, details.verified, details.stats.follower_count)
```

Call `info()` first. Before that, a video's author, sound and hashtags have no counts, and nothing is filled in for what you create from a name, ID or URL, or for a user from a search or a comment.

A comment has no `info()`. Its `details` are filled in when you get it, and its counts are not under `stats`: use `details.digg_count` for likes and `details.reply_comment_total` for replies, which is `None` on a reply. A playlist's count is `details.video_count`.

Counts are numbers, so you don't need `int()`. They come from TikTok's newer `statsV2` if it is there, so they can differ from `sound.stats` and `hashtag.stats`. A field is `None` if TikTok did not send it or changed it, and the rest still work. Except for comments and playlists, `details.stats` is always there, so reading a count from it is safe. `details.model_dump()` gives a plain dictionary.

## Save to a table

This needs `pip install pandas`.

```python
import pandas as pd

rows = []
async for video in api.hashtag(name="cooking").videos(count=100):
    rows.append({
        "id": video.id,
        "created": video.create_time,
        "author": video.author.username,
        "description": video.as_dict.get("desc"),
        "plays": int(video.stats["playCount"]),
        "likes": int(video.stats["diggCount"]),
    })

pd.DataFrame(rows).to_csv("videos.csv", index=False)
```

`create_time` is in your computer's time zone. `video.details.create_time` is the same moment in UTC. For a comment's date, use `comment.details.create_time`, also in UTC, or `comment.as_dict["create_time"]`, which is in seconds since 1970 (UTC).

## Know the limits of the data

- **It is not a complete list or a random sample.** TikTok decides what to return and in what order.
- **Two runs can differ**, even with the same code.
- **Hashtag lists include related videos.** Many don't have the hashtag, so check `video.hashtags` if you need it.
- **Counts such as plays and likes are from the moment you asked.** Save the date you collected them.

## Count and cursor

- `count` is the most items you get. You may get fewer.
- `cursor` is TikTok's own value for the next page. Its format depends on the endpoint and can change, so leave it alone and raise `count` to get more. `video.related_videos()` accepts it but ignores it.

You can't resume a loop where it stopped, because these methods don't tell you the cursor they reached. Start again and skip the IDs you already saved. If you need the cursor, use `make_request()`.

## Call other endpoints

`make_request()` sends a request to any TikTok web address that returns JSON. TikTok's page signs the request, so leave `msToken` and `X-Bogus` out of `params`. End the URL with a slash, such as `/api/recommend/item_list/`, and put everything after it in `params`. Without the slash the request isn't signed, and TikTok sends nothing back. Use it when there is no method for what you need. If TikTok answers with an error, you get that answer back instead of an exception, so check its `status_code` or `statusCode`. Anything other than 0 is an error. [Search videos by keyword](examples.md#search-videos-by-keyword) is a full example.
