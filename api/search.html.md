<a id="tiktokapi-api-search-module"></a>

# Search

Call it directly as `api.search.users("david teather")`. Only user search is built in. TikTok asks for a login to search for videos, and TikTokApi can't log in. Use [`Hashtag.videos()`](hashtag.html.md#TikTokApi.api.hashtag.Hashtag.videos) instead.

<a id="module-TikTokApi.api.search"></a>

<a id="TikTokApi.api.search.Search"></a>

### *class* Search

Bases: `object`

Contains methods about searching TikTok for a phrase.

<a id="TikTokApi.api.search.Search.users"></a>

#### *classmethod* users(search_term, count=10, cursor=0, \*\*kwargs) → AsyncIterator[[User](user.html.md#TikTokApi.api.user.User)]

Searches for users.

Note: If this returns nothing, try an ms_token from a browser that has already searched on TikTok.

* **Parameters:**
  * **search_term** (*str*) -- The phrase you want to search for.
  * **count** (*int*) -- The amount of users you want returned.
  * **cursor** (*int*) -- TikTok's own value for the next page. The format depends on the
    endpoint and can change. Most people should leave this alone and raise count.
    On 2026-12-29 it was a running count (10, 20, 30).
* **Returns:**
  Yields TikTokApi.user objects.
* **Return type:**
  async iterator/generator
* **Raises:**
  * [**EmptyResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request, or sends 5 empty pages in a row.
        Everything found before that was already returned.
  * [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
async for user in api.search.users('david teather'):
    print(user.username)
```

<a id="TikTokApi.api.search.Search.search_type"></a>

#### *classmethod* search_type(search_term, obj_type, count=10, cursor=0, \*\*kwargs) → AsyncIterator

Searches for a specific type of object. But you shouldn't use this directly, use the other methods.

Note: If this returns nothing, try an ms_token from a browser that has already searched on TikTok.
Note: Only user search is supported. TikTok asks for a login to search for videos.

* **Parameters:**
  * **search_term** (*str*) -- The phrase you want to search for.
  * **obj_type** (*str*) -- The type of object you want to search for (user)
  * **count** (*int*) -- The amount of users you want returned.
  * **cursor** (*int*) -- TikTok's own value for the next page. The format depends on the
    endpoint and can change. Most people should leave this alone and raise count.
* **Returns:**
  Yields TikTokApi.user objects.
* **Return type:**
  async iterator/generator
* **Raises:**
  * [**EmptyResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request, or sends 5 empty pages in a row.
        Everything found before that was already returned.
  * [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
async for user in api.search.search_type('david teather', 'user'):
    print(user.username)
```
