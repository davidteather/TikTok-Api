<a id="tiktokapi-api-playlist-module"></a>

# Playlist

Create one with `api.playlist(id="7426714779919797038")`, or get them from [`User.playlists()`](user.html.md#TikTokApi.api.user.User.playlists).

<a id="module-TikTokApi.api.playlist"></a>

<a id="TikTokApi.api.playlist.Playlist"></a>

### *class* Playlist(id: str | None = None, data: dict | None = None)

Bases: `object`

A TikTok video playlist.

### Example

```python
playlist = api.playlist(id='7426714779919797038')
```

<a id="TikTokApi.api.playlist.Playlist.name"></a>

#### name *: str | None*

The name of the playlist.

<a id="TikTokApi.api.playlist.Playlist.video_count"></a>

#### video_count *: int | None*

The video count of the playlist.

<a id="TikTokApi.api.playlist.Playlist.creator"></a>

#### creator *: [User](user.html.md#TikTokApi.api.user.User) | None*

The creator of the playlist.

<a id="TikTokApi.api.playlist.Playlist.cover_url"></a>

#### cover_url *: str | None*

The cover URL of the playlist.

<a id="TikTokApi.api.playlist.Playlist.details"></a>

#### details *: [PlaylistDetails](#TikTokApi.models.PlaylistDetails)*

The playlist as typed fields, read from as_dict each time. Nothing is filled in for a
playlist from api.playlist() until info() is called. Needs `pip install "TikTokApi[models]"`.

<a id="TikTokApi.api.playlist.Playlist.id"></a>

#### id *: str | None*

The ID of the playlist.

<a id="TikTokApi.api.playlist.Playlist.as_dict"></a>

#### as_dict *: dict*

The raw data associated with this Playlist.

<a id="TikTokApi.api.playlist.Playlist.info"></a>

#### *async* info(\*\*kwargs) → dict

Returns a dictionary of information associated with this Playlist.

* **Returns:**
  A dictionary of information associated with this Playlist.
* **Return type:**
  dict
* **Raises:**
  * [**EmptyResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request.
  * [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
playlist_data = await api.playlist(id='7426714779919797038').info()
```

<a id="TikTokApi.api.playlist.Playlist.videos"></a>

#### *async* videos(count=30, cursor=0, \*\*kwargs) → AsyncIterator[[Video](video.html.md#TikTokApi.api.video.Video)]

Returns the videos in this playlist.

* **Parameters:**
  * **count** (*int*) -- The amount of videos you want returned.
  * **cursor** (*int*) -- TikTok's own value for the next page. The format depends on the
    endpoint and can change. Most people should leave this alone and raise count.
* **Returns:**
  Yields TikTokApi.video objects.
* **Return type:**
  async iterator/generator
* **Raises:**
  * [**EmptyResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request, or sends 5 empty pages in a row.
        Everything found before that was already returned.
  * [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
async for video in api.playlist(id='7426714779919797038').videos():
    print(video.id)
```

## Details

[`Playlist.details`](#TikTokApi.api.playlist.Playlist.details) gives you these. Version 7.6.0 and earlier do not have it. [Typed fields](../reading-data.html.md#typed-fields) shows how to use them.

<a id="TikTokApi.models.PlaylistDetails"></a>

### *class* PlaylistDetails

The fields of a playlist. Its creator has its own `details`.

<a id="TikTokApi.models.PlaylistDetails.id"></a>

#### id *: str | None*

<a id="TikTokApi.models.PlaylistDetails.name"></a>

#### name *: str | None*

<a id="TikTokApi.models.PlaylistDetails.cover"></a>

#### cover *: str | None*

The address of the cover image.

<a id="TikTokApi.models.PlaylistDetails.video_count"></a>

#### video_count *: int | None*

<a id="TikTokApi.models.PlaylistDetails.from_raw_data"></a>

#### *classmethod* from_raw_data(data: Any) → Self

Reads the data of an `as_dict`. It never raises for missing or unexpected fields.
