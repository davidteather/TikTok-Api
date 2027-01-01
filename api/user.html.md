<a id="tiktokapi-api-user-module"></a>

# User

Create one with `api.user(username="therock")`. [`info()`](#TikTokApi.api.user.User.info) needs a username. The other methods need `sec_uid`, another ID TikTok gives each user. They make an extra request to find it.

<a id="module-TikTokApi.api.user"></a>

<a id="TikTokApi.api.user.User"></a>

### *class* User(username: str | None = None, user_id: str | None = None, sec_uid: str | None = None, data: dict | None = None)

Bases: `object`

A TikTok User.

### Example

```python
user = api.user(username='therock')
```

<a id="TikTokApi.api.user.User.user_id"></a>

#### user_id *: str*

The  ID of the user.

<a id="TikTokApi.api.user.User.sec_uid"></a>

#### sec_uid *: str*

The sec UID of the user.

<a id="TikTokApi.api.user.User.username"></a>

#### username *: str*

The username of the user.

<a id="TikTokApi.api.user.User.details"></a>

#### details *: [UserDetails](#TikTokApi.models.UserDetails)*

The user's profile as typed fields, read from as_dict each time. Call info() first,
because most or all of them are None before that. Needs `pip install "TikTokApi[models]"`.

<a id="TikTokApi.api.user.User.as_dict"></a>

#### as_dict *: dict*

The raw data associated with this user.

<a id="TikTokApi.api.user.User.info"></a>

#### *async* info(\*\*kwargs) → dict

Returns a dictionary of information associated with this User.

* **Returns:**
  A dictionary of information associated with this User.
* **Return type:**
  dict
* **Raises:**
  * [**EmptyResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request.
  * [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
user_data = await api.user(username='therock').info()
```

<a id="TikTokApi.api.user.User.playlists"></a>

#### *async* playlists(count=20, cursor=0, \*\*kwargs) → AsyncIterator[[Playlist](playlist.html.md#TikTokApi.api.playlist.Playlist)]

Returns a user's playlists.

* **Parameters:**
  * **count** (*int*) -- The amount of playlists you want returned.
  * **cursor** (*int*) -- TikTok's own value for the next page. The format depends on the
    endpoint and can change. Most people should leave this alone and raise count.
* **Returns:**
  Yields TikTokApi.playlist objects.
* **Return type:**
  async iterator/generator
* **Raises:**
  * [**EmptyResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request, or sends 5 empty pages in a row.
        Everything found before that was already returned.
  * [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
async for playlist in api.user(username='therock').playlists():
    print(playlist.name)
```

<a id="TikTokApi.api.user.User.videos"></a>

#### *async* videos(count=30, cursor=0, \*\*kwargs) → AsyncIterator[[Video](video.html.md#TikTokApi.api.video.Video)]

Returns a user's videos.

* **Parameters:**
  * **count** (*int*) -- The amount of videos you want returned.
  * **cursor** (*int*) -- TikTok's own value for the next page. The format depends on the
    endpoint and can change. Most people should leave this alone and raise count.
    On 2026-12-29 it was a timestamp in milliseconds, such as 1797556411992.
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
async for video in api.user(username="davidteathercodes").videos():
    print(video.id)
```

<a id="TikTokApi.api.user.User.liked"></a>

#### *async* liked(count: int = 30, cursor: int = 0, \*\*kwargs) → AsyncIterator[[Video](video.html.md#TikTokApi.api.video.Video)]

Returns a user's liked posts if public. Most users keep them private, which gives no videos.
They are public when openFavorite is true in the user part of user.info().

* **Parameters:**
  * **count** (*int*) -- The amount of recent likes you want returned.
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
async for video in api.user(username="spotify").liked():
    print(video.id)
```

## Details

[`User.details`](#TikTokApi.api.user.User.details) gives you these. Version 7.6.0 and earlier do not have it. [Typed fields](../reading-data.html.md#typed-fields) shows how to use them.

<a id="TikTokApi.models.UserDetails"></a>

### *class* UserDetails

The fields of a user's profile.

<a id="TikTokApi.models.UserDetails.id"></a>

#### id *: str | None*

<a id="TikTokApi.models.UserDetails.sec_uid"></a>

#### sec_uid *: str | None*

<a id="TikTokApi.models.UserDetails.unique_id"></a>

#### unique_id *: str | None*

The username.

<a id="TikTokApi.models.UserDetails.nickname"></a>

#### nickname *: str | None*

The display name.

<a id="TikTokApi.models.UserDetails.signature"></a>

#### signature *: str | None*

The bio.

<a id="TikTokApi.models.UserDetails.verified"></a>

#### verified *: bool | None*

<a id="TikTokApi.models.UserDetails.private_account"></a>

#### private_account *: bool | None*

<a id="TikTokApi.models.UserDetails.stats"></a>

#### stats *: [UserStats](#TikTokApi.models.UserStats)*

Only filled after [`User.info()`](#TikTokApi.api.user.User.info).

<a id="TikTokApi.models.UserDetails.from_raw_data"></a>

#### *classmethod* from_raw_data(data: Any) → Self

Reads the data of an `as_dict`. It never raises for missing or unexpected fields.

<a id="TikTokApi.models.UserStats"></a>

### *class* UserStats

The counts on a user's profile.

<a id="TikTokApi.models.UserStats.follower_count"></a>

#### follower_count *: int | None*

<a id="TikTokApi.models.UserStats.following_count"></a>

#### following_count *: int | None*

<a id="TikTokApi.models.UserStats.heart_count"></a>

#### heart_count *: int | None*

Likes on all of the user's videos.

<a id="TikTokApi.models.UserStats.video_count"></a>

#### video_count *: int | None*
