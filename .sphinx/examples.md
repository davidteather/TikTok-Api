---
myst:
  html_meta:
    description: Complete TikTokApi scripts for trending, users, a user's latest videos, comments, hashtags, sounds, playlists and search.
---

# Examples

Each script runs on its own. Save it and run it with `python`. The scripts use your [`ms_token`](ms-token.md) if you set one, but you don't need to. They all come from the [examples folder](https://github.com/davidteather/TikTok-Api/tree/main/examples).

## Trending videos

```{literalinclude} ../examples/trending_example.py
:language: python
```

## A user's latest videos and comments

TikTok lists up to 3 pinned videos first, even old ones. This asks for 13 videos, sorts them by date and keeps 10.

```{literalinclude} ../examples/latest_videos_example.py
:language: python
```

## User profile, videos and playlists

```{literalinclude} ../examples/user_example.py
:language: python
```

## Video details and download

```{literalinclude} ../examples/video_example.py
:language: python
```

## Comments and replies

```{literalinclude} ../examples/comment_example.py
:language: python
```

## Hashtag videos

```{literalinclude} ../examples/hashtag_example.py
:language: python
```

## Sound videos

```{literalinclude} ../examples/sound_example.py
:language: python
```

## Playlists

```{literalinclude} ../examples/playlist_example.py
:language: python
```

## Search users

If this returns nothing, set an [`ms_token`](ms-token.md) from a browser that has already searched on TikTok.

```{literalinclude} ../examples/search_example.py
:language: python
```

## Search videos by keyword

There is no built-in method for this, so it calls the endpoint with `make_request()`.

```{literalinclude} ../examples/video_keyword_search_example.py
:language: python
```

## Proxies

See [Proxies](proxies.md), or the longer [proxy provider script](https://github.com/davidteather/TikTok-Api/blob/main/examples/proxy_provider_example.py).
