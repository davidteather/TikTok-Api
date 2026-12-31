<a id="tiktokapi-api-trending-module"></a>

# Trending

Call it directly as `api.trending.videos(count=30)`.

<a id="module-TikTokApi.api.trending"></a>

<a id="TikTokApi.api.trending.Trending"></a>

### *class* Trending

Bases: `object`

Contains methods related to trending objects on TikTok.

<a id="TikTokApi.api.trending.Trending.videos"></a>

#### *classmethod* videos(count=30, \*\*kwargs) → AsyncIterator[[Video](video.md#TikTokApi.api.video.Video)]

Returns Videos that are trending on TikTok.

* **Parameters:**
  **count** (*int*) -- The amount of videos you want returned.
* **Returns:**
  Yields TikTokApi.video objects.
* **Return type:**
  async iterator/generator
* **Raises:**
  * [**EmptyResponseException**](../TikTokApi.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request, or sends 5 empty pages in a row.
        Everything found before that was already returned.
  * [**InvalidResponseException**](../TikTokApi.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
async for video in api.trending.videos():
    print(video.id)
```
