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
