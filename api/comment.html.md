<a id="tiktokapi-api-comment-module"></a>

# Comment

You get these from [`Video.comments()`](video.html.md#TikTokApi.api.video.Video.comments). To load replies for a comment you build yourself, pass its `video_id`.

<a id="module-TikTokApi.api.comment"></a>

<a id="TikTokApi.api.comment.Comment"></a>

### *class* Comment(data: dict | None = None, video_id: str | None = None)

Bases: `object`

A TikTok Comment.

A comment that is a sticker arrives with `text` set to `"[Sticker]"`,
sometimes followed by other text the commenter added. TikTok's web
comment endpoint does not include the sticker image or a URL for it, so
there is no sticker asset to retrieve from the comment data. Use
[`is_sticker`](#TikTokApi.api.comment.Comment.is_sticker) to recognise these comments.

### Example

```python
async for comment in video.comments():
    print(comment.text)
    print(comment.as_dict)
```

<a id="TikTokApi.api.comment.Comment.id"></a>

#### id *: str*

The id of the comment

<a id="TikTokApi.api.comment.Comment.author"></a>

#### author *: [User](user.html.md#TikTokApi.api.user.User)*

The author of the comment

<a id="TikTokApi.api.comment.Comment.text"></a>

#### text *: str*

The contents of the comment

<a id="TikTokApi.api.comment.Comment.likes_count"></a>

#### likes_count *: int*

The amount of likes of the comment

<a id="TikTokApi.api.comment.Comment.details"></a>

#### details *: [CommentDetails](#TikTokApi.models.CommentDetails)*

The comment as typed fields, read from as_dict each time.
Needs `pip install "TikTokApi[models]"`.

<a id="TikTokApi.api.comment.Comment.video_id"></a>

#### video_id *: str | None*

The ID of the video this comment is on. Needed by replies()

<a id="TikTokApi.api.comment.Comment.as_dict"></a>

#### as_dict *: dict*

The raw data associated with this comment

<a id="TikTokApi.api.comment.Comment.is_sticker"></a>

#### *property* is_sticker *: bool*

Whether this comment is a sticker.

TikTok reports a sticker comment with `text` starting with the
`"[Sticker]"` placeholder, and does not include the sticker image
or a URL for it in the comment data.

<a id="TikTokApi.api.comment.Comment.replies"></a>

#### *async* replies(count=20, cursor=0, \*\*kwargs) → AsyncIterator[[Comment](#TikTokApi.api.comment.Comment)]

Returns the replies to a comment.

* **Parameters:**
  * **count** (*int*) -- The amount of replies you want returned.
  * **cursor** (*int*) -- TikTok's own value for the next page. The format depends on the
    endpoint and can change. Most people should leave this alone and raise count.
* **Returns:**
  Yields TikTokApi.comment objects.
* **Return type:**
  async iterator/generator
* **Raises:**
  * **TypeError** -- If the comment was created without a video_id.
  * [**EmptyResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request, or sends 5 empty pages in a row.
        Everything found before that was already returned.
  * [**InvalidResponseException**](../TikTokApi.html.md#TikTokApi.exceptions.InvalidResponseException) -- If TikTok returns an invalid response, or one we don't understand.

### Example

```python
async for comment in api.video(id='7248300636498890011').comments():
    async for reply in comment.replies(count=5):
        print(reply.text)
```

## Details

[`Comment.details`](#TikTokApi.api.comment.Comment.details) gives you these. Version 7.6.0 and earlier do not have it. [Typed fields](../reading-data.html.md#typed-fields) shows how to use them.

<a id="TikTokApi.models.CommentDetails"></a>

### *class* CommentDetails

The fields of a comment or a reply.

<a id="TikTokApi.models.CommentDetails.cid"></a>

#### cid *: str | None*

The ID of the comment.

<a id="TikTokApi.models.CommentDetails.text"></a>

#### text *: str | None*

<a id="TikTokApi.models.CommentDetails.create_time"></a>

#### create_time *: datetime | None*

In UTC.

<a id="TikTokApi.models.CommentDetails.digg_count"></a>

#### digg_count *: int | None*

Likes.

<a id="TikTokApi.models.CommentDetails.reply_comment_total"></a>

#### reply_comment_total *: int | None*

Replies to the comment. TikTok does not send it for a reply.

<a id="TikTokApi.models.CommentDetails.reply_id"></a>

#### reply_id *: str | None*

The ID of the comment that a reply belongs to, or "0" if it is not a reply.

<a id="TikTokApi.models.CommentDetails.aweme_id"></a>

#### aweme_id *: str | None*

The ID of the video.
