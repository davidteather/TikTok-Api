---
myst:
  html_meta:
    description: Short answers about TikTokApi, such as video search, followers, regions, captions, downloads, Docker keys and TikTok's status codes.
---

# Frequently asked questions

Click a question to open its answer. If you have an error message, look in [Troubleshooting](troubleshooting.md) instead.

The snippets need an open session, and some need a `video` you already have. Put them where the comment is in [this script](reading-data.md).

## What you can read

(search-videos)=
### Can I search for videos?

No. TikTok asks for a login to search for videos, and TikTokApi can't log in. Use a hashtag instead:

```python
async for video in api.hashtag(name="funnycats").videos(count=30):
    print(video.id, video.as_dict["desc"])
```

You can still [search for users](examples.md#search-users).

(followers-and-login)=
### Can I get followers, post or log in?

No. TikTokApi only reads public data, so it can't log in, post, like, follow or read private accounts. It also has no method that lists a user's followers or the accounts they follow. `user.info()` has both counts:

```python
data = await api.user(username="nasa").info()
stats = data["userInfo"]["stats"]
print(stats["followerCount"], stats["followingCount"])
```

(region)=
### Can I choose a country, or see where a video is from?

There is no setting that picks a country. A different language and time zone can change which videos TikTok sends, but don't count on it. Put this in place of the `create_sessions` line in the script:

```python
await api.create_sessions(
    num_sessions=1,
    context_options={
        "locale": "pt-BR",
        "timezone_id": "America/Sao_Paulo",
    },
)
```

On January 1, 2027, three tries gave 17, 12 and 8 Portuguese videos out of 40 trending ones, and one try without these settings gave none. Two tries with `ja-JP` still gave mostly English videos. We have not tested a proxy in another country.

To see where a video was made, call `await video.info()` and read `video.as_dict.get("locationCreated")`, which is a country code such as `US`. Videos from a list don't have it until you [make them again from their link](faq.md#need-video-info). The user profiles we checked had no country.

(captions)=
### Can I get captions or a transcript?

Yes, if TikTok has captions for the video. Many videos have none. This saves each language as a WebVTT file, which is text with times. Some videos list a language twice, and this skips the copy in another format:

```python
import requests

for captions in video.as_dict["video"].get("subtitleInfos") or []:
    if captions.get("Format") == "webvtt":
        with open(f"{video.id}-{captions['LanguageCodeName']}.vtt", "wb") as f:
            f.write(requests.get(captions["Url"]).content)
```

Use a video from a list, or call `await video.info()` first. The links expire, so save the files rather than the links.

(newest-videos)=
### Can I filter by date, or get only the newest videos?

TikTok has no date filter, so check `create_time` yourself:

```python
from datetime import datetime, timedelta

last_month = datetime.now() - timedelta(days=30)
async for video in api.user(username="nasa").videos(count=50):
    if video.create_time > last_month:
        print(video.id, video.create_time)
```

Raise `count` if the account posts more than that in a month. A user's videos come newest first, after up to 3 pinned ones that can be old. To get exactly the newest 10, [ask for 13 and sort them](examples.md#a-users-latest-videos-and-comments). Hashtag, sound and trending lists are not in date order.

(fewer-videos)=
### Why did I get fewer videos than I asked for?

`count` is the most you get, not a promise. TikTok decides how many videos it shows to someone who isn't logged in, and for some hashtags that is only a few. [The loop ends early or with no items](troubleshooting.md#the-loop-ends-early-or-with-no-items) explains how to check what TikTok shows.

## How to use it

(need-ms-token)=
### Do I need an ms_token?

No. Each session uses the one TikTok gives its browser. If your requests return nothing, you can try [one from your own browser](ms-token.md). You don't need a TikTok account for it.

(need-video-info)=
### Do I need to call video.info()?

Not for videos from a list, such as `user.videos()` or `hashtag.videos()`. They already have their description, author, date and stats. Call it for a video you made from a link, or when you need a field that lists leave out, such as [`locationCreated`](faq.md#region).

`info()` needs the video's link, which videos from a list don't have. Make the video again from its link first:

```python
link = f"https://www.tiktok.com/@{video.author.username}/video/{video.id}"
video = api.video(url=link)
await video.info()
```

(info-blocks)=
### Why do my other tasks stop while video.info() runs?

`video.info()` makes a blocking request, so nothing else in your program runs until TikTok answers. That also means `asyncio.gather()` doesn't make it faster, and `asyncio.wait_for()` can't interrupt it. Skip it when [you don't need it](faq.md#need-video-info).

`video.bytes()` blocks too. To let other tasks run during a download, stream it:

```python
with open("video.mp4", "wb") as f:
    async for chunk in await video.bytes(stream=True):
        f.write(chunk)
```

With a `socks4` proxy, [streaming blocks as well](proxies.md#video-downloads).

(download)=
### How do I download a video or the images of a photo post?

```python
with open("video.mp4", "wb") as f:
    f.write(await video.bytes())
```

Use a video from a list, or call `await video.info()` first. In version 7.6.0 and earlier, a video from a list usually gives you TikTok's "Access Denied" page instead of the video.

A photo post has no video file. Its images are in `video.image_urls`, which version 7.6.0 and earlier do not have. [Download a slideshow](reading-data.md#download-a-slideshow) saves them.

(docker-keys)=
### How do I pass my ms_token or proxy keys in Docker?

Pass them when the container starts. Use `-e NAME` for one that is set in your terminal, or `--env-file` for a whole file:

```sh
docker run --rm -e ms_token tiktokapi:latest python3 your_script.py
docker run --rm --env-file .env tiktokapi:latest python3 your_script.py
```

Write plain `NAME=value` lines in the file, without quotes, because Docker keeps the quotes as part of the value. Never put keys in the Dockerfile, and [keep `.env` out of the image](install.md#docker). If you built an image with `.env` in the folder before, the keys may still be in it. Build it again, and replace the keys if you shared it.

(status-codes)=
### What do TikTok's status codes mean?

We know of no official list. TikTok puts the code in `statusCode` or `status_code`, and the library puts it in `error.error_code` when you catch an `InvalidResponseException`. It is `None` if TikTok sent no error code. For `video.info()`, it is the HTTP status instead, such as `200` for a video that doesn't exist. `make_request()` raises no exception for these codes, so read the code from the answer it returns.

We got these on January 1, 2027. The words in quotes are TikTok's own.

| Code | When we got it |
| --- | --- |
| `0` | No error. TikTok also sends it for some things that don't exist, such as a made-up playlist |
| `2483` | "Please login your account first", for a video search |
| `10201` | A value TikTok doesn't accept, such as a `count` of 300 in your own `make_request()` call |
| `10203` | A sound that doesn't exist |
| `10204` | "item doesn't exist", for a video |
| `10205` | A hashtag that doesn't exist |
| `10221` | "user banned", on the page of a username that doesn't exist |
| `10222` | "author_secret", for a video from a private account |
| `100002` | `user.info()` for a username that doesn't exist |

We read `10204`, `10221` and `10222` in TikTok's web pages, not in `error.error_code`.

These are older reports from [#403](https://github.com/davidteather/TikTok-Api/issues/403). We could not confirm them, and they may have changed.

| Code | What people said | Reported |
| --- | --- | --- |
| `10000` | TikTok shows a captcha | December 2020 |
| `10102` | You need to log in | January 2021 |
| `10204` | The video may be blocked in your country | March 2022 |
| `10215`, `10217` | The video is unavailable | June 2021 |
| `10216` | The video is private | June 2021 |
| `10404` | A limit on related videos | December 2021 |
| `209002` | You need to log in to see this profile, because TikTok says some people may find it uncomfortable | May 2025 |

[This comment](https://github.com/davidteather/TikTok-Api/issues/403#issuecomment-971818109) lists more names from TikTok's website code in November 2021.
