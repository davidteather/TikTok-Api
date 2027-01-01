<a id="tiktokapi-api-hashtag-module"></a>

# Hashtag

Create one with `api.hashtag(name="cooking")`, without the `#`.

<a id="module-TikTokApi.api.hashtag"></a>

<a id="TikTokApi.api.hashtag.Hashtag"></a>

### *class* Hashtag(name: str | None = None, id: str | None = None, data: dict | None = None)

Bases: `object`

A TikTok Hashtag/Challenge.

### Example

```python
hashtag = api.hashtag(name='cooking')
async for video in hashtag.videos():
    print(video.id)
```

<a id="TikTokApi.api.hashtag.Hashtag.details"></a>

#### details *: [HashtagDetails](#TikTokApi.models.HashtagDetails)*

The hashtag as typed fields, read from as_dict each time. Nothing is filled in for
a hashtag from api.hashtag() until info() is called. Needs `pip install "TikTokApi[models]"`.

<a id="TikTokApi.api.hashtag.Hashtag.name"></a>

#### name *: str | None*

The name of the hashtag (omitting the #)

<a id="TikTokApi.api.hashtag.Hashtag.id"></a>

#### id *: str | None*

The ID of the hashtag

<a id="TikTokApi.api.hashtag.Hashtag.as_dict"></a>

#### as_dict *: dict*

The raw data associated with this hashtag.

<a id="TikTokApi.api.hashtag.Hashtag.info"></a>

#### *async* info(\*\*kwargs) → dict

Returns all information sent by TikTok related to this hashtag.

### Example

```python
hashtag = api.hashtag(name='cooking')
hashtag_data = await hashtag.info()
```

<a id="TikTokApi.api.hashtag.Hashtag.videos"></a>

#### *async* videos(count=30, cursor=0, \*\*kwargs) → AsyncIterator[[Video](video.html.md#TikTokApi.api.video.Video)]

Returns the videos TikTok lists for this hashtag. Some don't have it in the caption.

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
async for video in api.hashtag(name='cooking').videos():
    print(video.id)
```

## Details

[`Hashtag.details`](#TikTokApi.api.hashtag.Hashtag.details) gives you these. Version 7.6.0 and earlier do not have it. [Typed fields](../reading-data.html.md#typed-fields) shows how to use them.

<a id="TikTokApi.models.HashtagDetails"></a>

### *class* HashtagDetails

The fields of a hashtag.

<a id="TikTokApi.models.HashtagDetails.id"></a>

#### id *: str | None*

<a id="TikTokApi.models.HashtagDetails.title"></a>

#### title *: str | None*

The name, without the #.

<a id="TikTokApi.models.HashtagDetails.desc"></a>

#### desc *: str | None*

<a id="TikTokApi.models.HashtagDetails.stats"></a>

#### stats *: [HashtagStats](#TikTokApi.models.HashtagStats)*

Only filled after [`Hashtag.info()`](#TikTokApi.api.hashtag.Hashtag.info).

<a id="TikTokApi.models.HashtagDetails.from_raw_data"></a>

#### *classmethod* from_raw_data(data: Any) → Self

Reads the data of an `as_dict`. It never raises for missing or unexpected fields.

<a id="TikTokApi.models.HashtagStats"></a>

### *class* HashtagStats

The counts on a hashtag's page.

<a id="TikTokApi.models.HashtagStats.video_count"></a>

#### video_count *: int | None*

<a id="TikTokApi.models.HashtagStats.view_count"></a>

#### view_count *: int | None*
