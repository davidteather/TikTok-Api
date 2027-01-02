# Frequently asked questions

Click a question to open its answer. If you have an error message, look in [Troubleshooting](troubleshooting.html.md) instead.

The snippets need an open session, and some need a `video` you already have. Put them where the comment is in [this script](reading-data.html.md).

## What you can read

<a id="search-videos"></a>

### Can I search for videos?

No. TikTok asks for a login to search for videos, and TikTokApi can't log in. Use a hashtag instead:

```python
async for video in api.hashtag(name="funnycats").videos(count=30):
    print(video.id, video.as_dict["desc"])
```

You can still [search for users](examples.html.md#search-users).

<a id="region"></a>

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

To see where a video was made, call `await video.info()` and read `video.as_dict.get("locationCreated")`, which is a country code such as `US`. Videos from a list don't have it until you [make them again from their link](#need-video-info). The user profiles we checked had no country.

<a id="captions"></a>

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

<a id="newest-videos"></a>

### Can I filter by date, or get only the newest videos?

TikTokApi has no date filter, so check `create_time` yourself:

```python
from datetime import datetime, timedelta

last_month = datetime.now() - timedelta(days=30)
async for video in api.user(username="nasa").videos(count=50):
    if video.create_time > last_month:
        print(video.id, video.create_time)
```

Raise `count` if the account posts more than that in a month. A user's videos come newest first, after up to 3 pinned ones that can be old. To get exactly the newest 10, [ask for 13 and sort them](examples.html.md#a-user-s-latest-videos-and-comments). Hashtag, sound and trending lists are not in date order.

<a id="sort-by-likes"></a>

### Can I sort by likes or views?

TikTokApi has no setting for that. Collect the videos first, then sort them:

```python
videos = [video async for video in api.hashtag(name="cooking").videos(count=100)]
videos.sort(key=lambda video: int(video.stats["diggCount"]), reverse=True)
for video in videos[:10]:
    print(video.stats["diggCount"], video.id)
```

Use `playCount` for views. You get the most liked of the videos TikTok sent, not of every video with the hashtag.

<a id="bio-and-link"></a>

### Can I get the bio and link from a profile?

Yes:

```python
data = await api.user(username="nasa").info()
user = data["userInfo"]["user"]
print(user["signature"])
print((user.get("bioLink") or {}).get("link"))
```

The profiles we checked had no separate field for Instagram or YouTube.

<a id="save-to-csv"></a>

### Can I save the results to CSV or Excel?

Yes. [Save to a table](reading-data.html.md#save-to-a-table) writes a CSV file, which Excel can open.

<a id="fewer-videos"></a>

### Why did I get fewer videos than I asked for?

`count` is the most you get, not a promise. TikTok decides how many videos it shows to someone who isn't logged in, and for some hashtags that is only a few. [The loop ends early or with no items](troubleshooting.html.md#the-loop-ends-early-or-with-no-items) explains how to check what TikTok shows.

## What it can't do

TikTokApi only reads what anyone can see on TikTok.com without logging in.

Need more than that? Some of our [sponsors](https://davidteather.github.io/TikTok-Api/#sponsors) offer paid APIs that may cover it.

<a id="post-videos"></a>

### Can I post or upload videos?

No. TikTok has its own [Content Posting API](https://developers.tiktok.com/products/content-posting-api/) for that. You register an app with TikTok, and the owner of the account has to approve it.

<a id="send-messages"></a>

### Can I send or read messages?

No. Messages need a login, and TikTokApi can't log in.

<a id="like-follow-comment"></a>

### Can I like, follow or comment?

No. You can read what is already there, such as a video's [comments and replies](reading-data.html.md#videos-and-comments) and its likes in `video.stats["diggCount"]`.

<a id="followers-and-login"></a>

### Can I log in, or get a list of followers?

No. TikTokApi can't log in, so it can't read private accounts, and it can't create or manage accounts. It also has no method that lists a user's followers or the accounts they follow. `user.info()` has both counts:

```python
data = await api.user(username="nasa").info()
stats = data["userInfo"]["stats"]
print(stats["followerCount"], stats["followingCount"])
```

TikTokApi isn't made by TikTok, so we can't help with a problem with your account.

<a id="my-account"></a>

### Can I read my own For You page, favorites or analytics?

No, those need a login. `api.trending.videos()` gives you what TikTok shows to someone who isn't logged in. TikTok can [send you a copy of your own data](https://support.tiktok.com/en/account-and-privacy/personalized-ads-and-data/requesting-your-data), such as your watch history.

<a id="more-views"></a>

### Can it get me more views, likes or followers?

No. It reads those numbers and can't change them.

<a id="live-streams"></a>

### Can I start a live stream or read its chat?

No. TikTokApi has nothing for TikTok Live. To read a stream's chat and other events, try [TikTokLive](https://github.com/isaackogan/TikTokLive), a Python library made by a friend of the project.

<a id="tiktok-shop"></a>

### Can I get products or sales from TikTok Shop?

No. TikTokApi has nothing for TikTok Shop.

<a id="find-users"></a>

### Can I find users by age, gender or country?

No. [User search](examples.html.md#search-users) only takes a search term, and the profiles we checked had no age, gender or country.

<a id="captchas"></a>

### Can it solve captchas?

No, and we won't add that. If TikTok refuses your requests, see [Troubleshooting](troubleshooting.html.md#emptyresponseexception). If your error mentions a captcha, you have [an old version](troubleshooting.html.md#old-versions).

## How to use it

<a id="need-ms-token"></a>

### Do I need an ms_token?

No. Each session uses the one TikTok gives its browser. If your requests return nothing, you can try [one from your own browser](ms-token.html.md). You don't need a TikTok account for it.

<a id="why-a-browser"></a>

### Why does it need a browser?

TikTok's own page has to sign each request. So TikTokApi opens the page in a browser, hidden by default, and sends the requests from inside it. We sent the trending request with plain `requests` on January 1, 2027, and TikTok's answer had no videos in it.

<a id="how-many-requests"></a>

### How many requests can I make before TikTok blocks me?

We don't know of a published limit or how long a block lasts, so we can't give you a safe number. TikTokApi doesn't slow your script down. Ask only for what you need, and wait between big jobs with `await asyncio.sleep(60)`. If answers start to come back empty, [stop and wait](troubleshooting.html.md#emptyresponseexception).

<a id="need-video-info"></a>

### Do I need to call video.info()?

Not for videos from a list, such as `user.videos()` or `hashtag.videos()`. They already have their description, author, date and stats. Call it for a video you made from a link, or when you need a field that lists leave out, such as [`locationCreated`](#region).

`info()` needs the video's link, which videos from a list don't have. Make the video again from its link first:

```python
link = f"https://www.tiktok.com/@{video.author.username}/video/{video.id}"
video = api.video(url=link)
await video.info()
```

<a id="info-blocks"></a>

### Why do my other tasks stop while video.info() runs?

`video.info()` makes a blocking request, so nothing else in your program runs until TikTok answers. That also means `asyncio.gather()` doesn't make it faster, and `asyncio.wait_for()` can't interrupt it. Skip it when [you don't need it](#need-video-info).

`video.bytes()` blocks too. To let other tasks run during a download, stream it:

```python
with open("video.mp4", "wb") as f:
    async for chunk in await video.bytes(stream=True):
        f.write(chunk)
```

With a `socks4` proxy, [streaming blocks as well](proxies.html.md#video-downloads).

<a id="download"></a>

### How do I download a video or the images of a photo post?

```python
with open("video.mp4", "wb") as f:
    f.write(await video.bytes())
```

Use a video from a list, or call `await video.info()` first. In version 7.6.0 and earlier, a video from a list usually gives you TikTok's "Access Denied" page instead of the video.

A photo post has no video file. Its images are in `video.image_urls`, which version 7.6.0 and earlier do not have. [Download a slideshow](reading-data.html.md#download-a-slideshow) saves them.

<a id="watermark"></a>

### Do downloaded videos have a watermark?

Some do. It depends on the file TikTok sends, and there is no setting for it. On January 1, 2027, we downloaded three videos in two ways. After `video.info()`, two of them had TikTok's logo. Straight from a list, none did.

<a id="access-denied"></a>

### Why does a video link say "Access Denied"?

TikTok refuses a video's main links, `playAddr` and `downloadAddr`, when they are opened without the session's cookies, and the links expire. The main link of a video from a list can fail even with the cookies. Use [`await video.bytes()`](#download) instead. In version 7.6.0 and earlier, a video from a list needs [`info()` first](#need-video-info).

<a id="docker-keys"></a>

### How do I pass my ms_token or proxy keys in Docker?

Pass them when the container starts. Use `-e NAME` for one that is set in your terminal, or `--env-file` for a whole file:

```sh
docker run --rm -e ms_token tiktokapi:latest python3 your_script.py
docker run --rm --env-file .env tiktokapi:latest python3 your_script.py
```

Write plain `NAME=value` lines in the file, without quotes, because Docker keeps the quotes as part of the value. Never put keys in the Dockerfile, and [keep `.env` out of the image](install.html.md#docker). If you built an image with `.env` in the folder before, the keys may still be in it. Build it again, and replace the keys if you shared it.

<a id="status-codes"></a>

### What do TikTok's status codes mean?

We know of no official list. TikTok puts the code in `statusCode` or `status_code`, and the library puts it in `error.error_code` when you catch an `InvalidResponseException`. It is `None` if TikTok sent no error code. For `video.info()`, it is the HTTP status instead, such as `200` for a video that doesn't exist. `make_request()` raises no exception for these codes, so read the code from the answer it returns.

We got these on January 1, 2027. The words in quotes are TikTok's own.

| Code     | When we got it                                                                              |
|----------|---------------------------------------------------------------------------------------------|
| `0`      | No error. TikTok also sends it for some things that don't exist, such as a made-up playlist |
| `2483`   | "Please login your account first", for a video search                                       |
| `10201`  | A value TikTok doesn't accept, such as a `count` of 300 in your own `make_request()` call   |
| `10203`  | A sound that doesn't exist                                                                  |
| `10204`  | "item doesn't exist", for a video                                                           |
| `10205`  | A hashtag that doesn't exist                                                                |
| `10221`  | "user banned", on the page of a username that doesn't exist                                 |
| `10222`  | "author_secret", for a video from a private account                                         |
| `100002` | `user.info()` for a username that doesn't exist                                             |

We read `10204`, `10221` and `10222` in TikTok's web pages, not in `error.error_code`.

These are older reports from [#403](https://github.com/davidteather/TikTok-Api/issues/403). We could not confirm them, and they may have changed.

| Code             | What people said                                                                                  | Reported      |
|------------------|---------------------------------------------------------------------------------------------------|---------------|
| `10000`          | TikTok shows a captcha                                                                            | December 2020 |
| `10102`          | You need to log in                                                                                | January 2021  |
| `10204`          | The video may be blocked in your country                                                          | March 2022    |
| `10215`, `10217` | The video is unavailable                                                                          | June 2021     |
| `10216`          | The video is private                                                                              | June 2021     |
| `10404`          | A limit on related videos                                                                         | December 2021 |
| `209002`         | You need to log in to see this profile, because TikTok says some people may find it uncomfortable | May 2025      |

[This comment](https://github.com/davidteather/TikTok-Api/issues/403#issuecomment-971818109) lists more names from TikTok's website code in November 2021.
