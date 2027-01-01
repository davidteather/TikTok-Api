<a id="tiktokapi-api-sound-module"></a>

# Sound

Create one with `api.sound(id="7016547803243022337")`. The ID is the number at the end of a sound's URL.

<a id="module-TikTokApi.api.sound"></a>

<a id="TikTokApi.api.sound.Sound"></a>

### *class* Sound(id: str | None = None, data: dict | None = None)

Bases: `object`

A TikTok Sound/Music/Song.

### Example

```python
sound = api.sound(id='7016547803243022337')
```

<a id="TikTokApi.api.sound.Sound.title"></a>

#### title *: str | None*

The title of the song.

<a id="TikTokApi.api.sound.Sound.author"></a>

#### author *: [User](user.html.md#TikTokApi.api.user.User) | None*

The author of the song (if it exists)

<a id="TikTokApi.api.sound.Sound.duration"></a>

#### duration *: int | None*

The duration of the song in seconds.

<a id="TikTokApi.api.sound.Sound.original"></a>

#### original *: bool | None*

Whether the song is original or not.

<a id="TikTokApi.api.sound.Sound.details"></a>

#### details *: [SoundDetails](#TikTokApi.models.SoundDetails)*

The sound as typed fields, read from as_dict each time. Nothing is filled in for
a sound from api.sound() until info() is called. Needs `pip install "TikTokApi[models]"`.

<a id="TikTokApi.api.sound.Sound.id"></a>

#### id *: str*

TikTok's ID for the sound

<a id="TikTokApi.api.sound.Sound.info"></a>

#### *async* info(\*\*kwargs) → dict

Returns all information sent by TikTok related to this sound.

* **Returns:**
  The raw data returned by TikTok.
* **Return type:**
  dict
* **Raises:**
  * [**EmptyResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request.
  * [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
sound_info = await api.sound(id='7016547803243022337').info()
```

<a id="TikTokApi.api.sound.Sound.videos"></a>

#### *async* videos(count=30, cursor=0, \*\*kwargs) → AsyncIterator[[Video](video.html.md#TikTokApi.api.video.Video)]

Returns Video objects of videos created with this sound.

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
async for video in api.sound(id='7016547803243022337').videos():
    print(video.id)
```

## Details

[`Sound.details`](#TikTokApi.api.sound.Sound.details) gives you these. Version 7.6.0 and earlier do not have it. [Typed fields](../reading-data.html.md#typed-fields) shows how to use them.

<a id="TikTokApi.models.SoundDetails"></a>

### *class* SoundDetails

The fields of a sound.

<a id="TikTokApi.models.SoundDetails.id"></a>

#### id *: str | None*

<a id="TikTokApi.models.SoundDetails.title"></a>

#### title *: str | None*

<a id="TikTokApi.models.SoundDetails.author_name"></a>

#### author_name *: str | None*

<a id="TikTokApi.models.SoundDetails.album"></a>

#### album *: str | None*

<a id="TikTokApi.models.SoundDetails.duration"></a>

#### duration *: int | None*

The length in seconds.

<a id="TikTokApi.models.SoundDetails.original"></a>

#### original *: bool | None*

<a id="TikTokApi.models.SoundDetails.play_url"></a>

#### play_url *: str | None*

<a id="TikTokApi.models.SoundDetails.cover_large"></a>

#### cover_large *: str | None*

<a id="TikTokApi.models.SoundDetails.stats"></a>

#### stats *: [SoundStats](#TikTokApi.models.SoundStats)*

Only filled after [`Sound.info()`](#TikTokApi.api.sound.Sound.info).

<a id="TikTokApi.models.SoundDetails.from_raw_data"></a>

#### *classmethod* from_raw_data(data: Any) → Self

Reads the data of an `as_dict`. It never raises for missing or unexpected fields.

<a id="TikTokApi.models.SoundStats"></a>

### *class* SoundStats

The counts on a sound's page.

<a id="TikTokApi.models.SoundStats.video_count"></a>

#### video_count *: int | None*
