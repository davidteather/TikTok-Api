<a id="tiktok-api-docs"></a>

# API reference

Start with [`TikTokApi`](TikTokApi.html.md#TikTokApi.tiktok.TikTokApi), which opens the browser and makes requests. It gives you one class for each kind of TikTok object.

| Class                                                   | Create it with                 | Methods                                               |
|---------------------------------------------------------|--------------------------------|-------------------------------------------------------|
| [User](api/user.html.md)     | `api.user(username="therock")` | `info()`, `videos()`, `liked()`, `playlists()`        |
| [Video](api/video.html.md)    | `api.video(url="...")`         | `info()`, `comments()`, `related_videos()`, `bytes()` |
| [Comment](api/comment.html.md)  | `video.comments()`             | `replies()`                                           |
| [Hashtag](api/hashtag.html.md)  | `api.hashtag(name="cooking")`  | `info()`, `videos()`                                  |
| [Sound](api/sound.html.md)    | `api.sound(id="...")`          | `info()`, `videos()`                                  |
| [Playlist](api/playlist.html.md) | `api.playlist(id="...")`       | `info()`, `videos()`                                  |
| [Search](api/search.html.md)   | `api.search`                   | `users()`                                             |
| [Trending](api/trending.html.md) | `api.trending`                 | `videos()`                                            |

`info()` and `bytes()` need `await`. Every other method in the table is an async generator, so loop over it with `async for`.
