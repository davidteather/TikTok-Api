<a id="tiktokapi-api-video-module"></a>

# Video

Create one with `api.video(url="...")`, `await api.video.from_url("...")` or `api.video(id="...")`. [`info()`](#TikTokApi.api.video.Video.info) needs the URL. [`bytes()`](#TikTokApi.api.video.Video.bytes) needs a video that already has data, so call `info()` first or use a video you got from another method. Version 7.6.0 and earlier do not have `from_url` or `image_urls`.

<a id="module-TikTokApi.api.video"></a>

<a id="TikTokApi.api.video.Video"></a>

### *class* Video(id: str | None = None, url: str | None = None, data: dict | None = None, \*\*kwargs)

Bases: `object`

A TikTok Video class

### Example

```python
video = api.video(id='7041997751718137094')
```

<a id="TikTokApi.api.video.Video.create_time"></a>

#### create_time *: datetime | None*

The creation time of the Video

<a id="TikTokApi.api.video.Video.stats"></a>

#### stats *: dict | None*

TikTok's stats of the Video

<a id="TikTokApi.api.video.Video.author"></a>

#### author *: [User](user.html.md#TikTokApi.api.user.User) | None*

The User who created the Video

<a id="TikTokApi.api.video.Video.sound"></a>

#### sound *: [Sound](sound.html.md#TikTokApi.api.sound.Sound) | None*

The Sound that is associated with the Video

<a id="TikTokApi.api.video.Video.hashtags"></a>

#### hashtags *: list[[Hashtag](hashtag.html.md#TikTokApi.api.hashtag.Hashtag)] | None*

A List of Hashtags on the Video

<a id="TikTokApi.api.video.Video.details"></a>

#### details *: [VideoDetails](#TikTokApi.models.VideoDetails)*

The video as typed fields, read from as_dict each time. Nothing is filled in for a
video from api.video() until info() is called. Needs `pip install "TikTokApi[models]"`.

<a id="TikTokApi.api.video.Video.image_urls"></a>

#### image_urls *: list[str]*

The links to the images of a photo post, in order, read from as_dict each time. Empty for
a normal video, and for a video from api.video() until info() is called.

<a id="TikTokApi.api.video.Video.url"></a>

#### url *: str | None*

The URL of the Video

<a id="TikTokApi.api.video.Video.as_dict"></a>

#### as_dict *: dict*

The raw data associated with this Video.

<a id="TikTokApi.api.video.Video.id"></a>

#### id *: str | None*

TikTok's ID of the Video

<a id="TikTokApi.api.video.Video.from_url"></a>

#### *async classmethod* from_url(url: str, \*\*kwargs) → [Video](#TikTokApi.api.video.Video)

Creates a video from its URL, like `api.video(url=...)`, without holding up your other
tasks while it looks up the ID. Links that redirect, such as `https://m.tiktok.com/v/...`, work too.
If your proxy needs `ignore_https_errors`, your other tasks still wait.

### Example

```python
video = await api.video.from_url('https://www.tiktok.com/@davidteathercodes/video/7074717081563942186')
await video.info()
```

<a id="TikTokApi.api.video.Video.info"></a>

#### *async* info(\*\*kwargs) → dict

Returns a dictionary of all data associated with a TikTok Video.

The video needs its url to be set.

Note: This is slow since it requires an HTTP request, avoid using this if possible.
Note: TikTok's page for a photo link has no data, so this asks for the same post's video page.

* **Returns:**
  A dictionary of all data associated with a TikTok Video.
* **Return type:**
  dict
* **Raises:**
  [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
url = "https://www.tiktok.com/@davidteathercodes/video/7106686413101468970"
video_info = await api.video(url=url).info()
```

<a id="TikTokApi.api.video.Video.bytes"></a>

#### *async* bytes(stream: bool = False, \*\*kwargs) → bytes | AsyncIterator[bytes]

Returns the bytes of a TikTok Video.

The video needs its data first. Call info() before this, or use a video that another method returned.

* **Parameters:**
  **stream** (*bool*) -- If True, returns an async iterator of chunks instead of all the bytes.
* **Returns:**
  The video file, or an async iterator of bytes if stream is True.
* **Return type:**
  bytes

### Example

```python
video = api.video(url='https://www.tiktok.com/@davidteathercodes/video/7074717081563942186')
await video.info()
video_bytes = await video.bytes()

# Saving The Video
with open('saved_video.mp4', 'wb') as output:
    output.write(video_bytes)

# Streaming (if stream=True)
async for chunk in await video.bytes(stream=True):
    print(len(chunk))
```

<a id="TikTokApi.api.video.Video.comments"></a>

#### *async* comments(count=20, cursor=0, \*\*kwargs) → AsyncIterator[[Comment](comment.html.md#TikTokApi.api.comment.Comment)]

Returns the comments of a TikTok Video.

* **Parameters:**
  * **count** (*int*) -- The amount of comments you want returned.
  * **cursor** (*int*) -- TikTok's own value for the next page. The format depends on the
    endpoint and can change. Most people should leave this alone and raise count.
    On 2026-12-29 it was 20 after a page with 15 comments, so it does not count
    the comments returned.
* **Returns:**
  Yields TikTokApi.comment objects.
* **Return type:**
  async iterator/generator
* **Raises:**
  * [**EmptyResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request, or sends 5 empty pages in a row.
        Everything found before that was already returned.
  * [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
async for comment in api.video(id='7248300636498890011').comments():
    print(comment.text)
```

<a id="TikTokApi.api.video.Video.related_videos"></a>

#### *async* related_videos(count: int = 30, cursor: int = 0, \*\*kwargs) → AsyncIterator[[Video](#TikTokApi.api.video.Video)]

Returns related videos of a TikTok Video.

* **Parameters:**
  * **count** (*int*) -- The amount of videos you want returned.
  * **cursor** (*int*) -- Accepted but never sent to TikTok, so it has no effect.
* **Returns:**
  Yields TikTokApi.video objects.
* **Return type:**
  async iterator/generator

### Example

```python
async for video in api.video(id='7041997751718137094').related_videos():
    print(video.id)
```

## Details

[`Video.details`](#TikTokApi.api.video.Video.details) gives you these. Version 7.6.0 and earlier do not have it. [Typed fields](../reading-data.html.md#typed-fields) shows how to use them.

<a id="TikTokApi.models.VideoDetails"></a>

### *class* VideoDetails

The fields of a video. Its author, sound and hashtags have their own `details`.

<a id="TikTokApi.models.VideoDetails.id"></a>

#### id *: str | None*

<a id="TikTokApi.models.VideoDetails.desc"></a>

#### desc *: str | None*

The caption.

<a id="TikTokApi.models.VideoDetails.create_time"></a>

#### create_time *: datetime | None*

In UTC. The older `video.create_time` is the same moment in your computer's time zone,
without saying so.

<a id="TikTokApi.models.VideoDetails.stats"></a>

#### stats *: [VideoStats](#TikTokApi.models.VideoStats)*

<a id="TikTokApi.models.VideoDetails.from_raw_data"></a>

#### *classmethod* from_raw_data(data: Any) → Self

Reads the data of an `as_dict`. It never raises for missing or unexpected fields.

<a id="TikTokApi.models.VideoStats"></a>

### *class* VideoStats

The counts on a video.

<a id="TikTokApi.models.VideoStats.play_count"></a>

#### play_count *: int | None*

<a id="TikTokApi.models.VideoStats.digg_count"></a>

#### digg_count *: int | None*

Likes.

<a id="TikTokApi.models.VideoStats.comment_count"></a>

#### comment_count *: int | None*

<a id="TikTokApi.models.VideoStats.share_count"></a>

#### share_count *: int | None*

<a id="TikTokApi.models.VideoStats.collect_count"></a>

#### collect_count *: int | None*

Times people added the video to their favorites.

<a id="TikTokApi.models.VideoStats.repost_count"></a>

#### repost_count *: int | None*
