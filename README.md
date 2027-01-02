# Unofficial TikTok API in Python

This is an unofficial api wrapper for TikTok.com in python. With this api you are able to call most trending and fetch specific user information as well as much more.

[![DOI](https://zenodo.org/badge/188710490.svg)](https://zenodo.org/badge/latestdoi/188710490) [![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white&style=flat-square)](https://www.linkedin.com/in/davidteather/) [![Sponsor Me](https://img.shields.io/static/v1?label=Sponsor&message=%E2%9D%A4&logo=GitHub)](https://github.com/sponsors/davidteather) [![GitHub release (latest by date)](https://img.shields.io/github/v/release/davidteather/TikTok-Api)](https://github.com/davidteather/TikTok-Api/releases) [![GitHub](https://img.shields.io/github/license/davidteather/TikTok-Api)](https://github.com/davidteather/TikTok-Api/blob/main/LICENSE) [![Downloads](https://pepy.tech/badge/tiktokapi)](https://pypi.org/project/TikTokApi/) ![](https://visitor-badge.laobi.icu/badge?page_id=davidteather.TikTok-Api) [![Support Server](https://img.shields.io/discord/783108952111579166.svg?color=7289da&logo=discord&style=flat-square)](https://discord.gg/yyPhbfma6f)

This api is designed to **retrieve data** TikTok. It **can not be used post or upload** content to TikTok on the behalf of a user. It has **no support for any user-authenticated routes**, if you can't access it while being logged out on their website you can't access it here.

## Sponsors

These sponsors have paid to be placed here or are my own affiliate links which I may earn a commission from, and beyond that I do not have any affiliation with them. The TikTokAPI package will always be free and open-source. If you wish to be a sponsor of this project check out my [GitHub sponsors page](https://github.com/sponsors/davidteather). The [sponsor guide](https://github.com/davidteather/TikTok-Api/blob/main/.agents/skills/add-sponsor/SKILL.md) explains the price and process.

<div align="center">
    <a href="https://tikapi.io/?ref=davidteather" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/tikapi.png" width="100" alt="TikApi">
        <div>
            <b>TikAPI</b> is a paid TikTok API service providing a full out-of-the-box solution, making life easier for developers — trusted by 500+ companies.
        </div>
    </a>
    <br>
    <a href="https://www.ensembledata.com/?utm_source=github&utm_medium=githubpage&utm_campaign=david_thea_github&utm_id=david_thea_github" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/EnsembleData.png" width="100" alt="Ensemble Data">
        <b></b>
        <div>
         <b>EnsembleData</b> is the leading API provider for scraping Tiktok, Instagram, Youtube, and more. <br> Trusted by the major influencer marketing and social media listening platforms.
        </div>
    </a>
    <br>
    <a href="https://www.importly.io/?utm_source=tiktok-api&utm_medium=sponsorship&utm_campaign=library-readme" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/importly.png" width="100" alt="Importly">
        <b></b>
        <div>
         <b>Getting blocked on your server?</b> Importly downloads videos, transcripts and metadata from TikTok, YouTube and 1,000+ other sites through one API. Free to try.
        </div>
    </a>
    <br>
    <a href="https://tikhub.io/?utm_source=github&utm_medium=readme&utm_campaign=tiktok_api&ref=github_davidteather_tiktokapi" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/tikhub.png" width="100" alt="TikHub API">
        <b></b>
        <div>
         <b>TikHub API Marketplace</b> offers 1,400+ API endpoints across 15+ social platforms,<br>including TikTok, Instagram, Threads, X, Reddit, etc., for just $1 per 1,000 requests.
        </div>
    </a>
    <br>
    <a href="https://go.dteather.com/webshare?src=tiktokapi&placement=readme" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/webshare.png" width="100" alt="Webshare Proxies">
        <b></b>
        <div>
         <b>Cheap, Reliable Proxies: </b> Supercharge your web scraping with fast, reliable proxies. Try 10 free datacenter proxies today!
        </div>
    </a>
</div>

## Table of Contents

- [Documentation](#documentation)
- [Getting Started](#getting-started)
  - [How to Support The Project](#how-to-support-the-project)
  - [Installing](#installing)
  - [Common Issues](#common-issues)
- [Quick Start Guide](#quick-start-guide)
  - [A user's latest videos and comments](#a-users-latest-videos-and-comments)
  - [Examples](https://github.com/davidteather/TikTok-Api/tree/main/examples)

## Documentation

You can find the full documentation [here](https://davidteather.github.io/TikTok-Api)

**Is it working?** The [status page](https://davidteather.github.io/TikTok-Api/status.html) shows what recent live checks found for each feature.

## Getting Started

To get started using this API follow the instructions below.

**Note:** If you want to learn how to web scrape websites check my [free and open-source course for learning everything web scraping](https://go.dteather.com/everything-web-scraping?src=tiktokapi&placement=readme)

### How to Support The Project

- Star the repo 😎
- Consider [sponsoring](https://github.com/sponsors/davidteather) me on GitHub
- Send me an email or a [LinkedIn](https://www.linkedin.com/in/davidteather/) message telling me what you're using the API for, I really like hearing what people are using it for.
- Submit PRs for issues :)

### Installing

**Note:** Installation requires python3.10+

If you run into an issue please check the closed issues on the github, although feel free to re-open a new issue if you find an issue that's been closed for a few months. The codebase can and does run into similar issues as it has before, because TikTok changes things up.

```sh
pip install TikTokApi
python -m playwright install
```

If you would prefer a video walk through of setting up this package [YouTube video](https://www.youtube.com/watch?v=-uCt1x8kINQ) just for that. (is a version out of date, installation is the same though)

If you want a quick video to listen for [TikTok Live](https://www.youtube.com/watch?v=307ijmA3_lc) events in python.

#### Docker Installation

Clone this repository onto a local machine (or just the Dockerfile and `.dockerignore`, since it installs TikTokApi from pip) then run the following commands.

```sh
docker build . -t tiktokapi:latest
docker run --rm -e ms_token tiktokapi:latest python3 your_script.py
```

`-e` passes one variable from your terminal, such as `-e WEBSHARE_API_KEY`. To pass several, such as `BRIGHTDATA_API_KEY` and `BRIGHTDATA_ZONE`, use `--env-file .env` with one plain `NAME=value` on each line. Don't put quotes around a value, because Docker keeps them as part of it. The `.dockerignore` keeps `.env` files out of the image, so make sure it is next to the Dockerfile.

**Note** this assumes your script is named your_script.py and lives in the root of this directory.

### Common Issues

- **EmptyResponseException** - this means TikTok is blocking the request and detects you're a bot. This can be a problem with your setup or the library itself. Partway through a list, it can also mean TikTok sent 5 empty pages in a row
  - check the [status page](https://davidteather.github.io/TikTok-Api/status.html) to see if the feature you're using fails for us too
  - you may need a proxy to successfully scrape TikTok, I've made a [web scraping lesson](https://go.dteather.com/everything-web-scraping-proxies?src=tiktokapi&placement=readme) explaining the differences of "tiers" of proxies, I've personally had success with [webshare's residential proxies](https://go.dteather.com/webshare?src=tiktokapi&placement=readme) (affiliate link), but you might have success on their free data center IPs or a cheaper competitor.
  - not sure which proxy provider will work for you? This library integrates with my [ProxyProviders](https://go.dteather.com/proxyproviders?src=tiktokapi&placement=readme) package, which makes it easy to try out and switch between different proxy providers with a single line via `create_sessions(proxy_provider=...)`. See [examples/proxy_provider_example.py](https://github.com/davidteather/TikTok-Api/blob/main/examples/proxy_provider_example.py) for usage.

- **Browser Has no Attribute** - make sure you ran `python3 -m playwright install`, if your error persists try the [playwright-python](https://github.com/microsoft/playwright-python) quickstart guide and diagnose issues from there.

- **API methods returning Coroutine** - many of the API's methods are async so make sure your program awaits them for proper functionality

## Quick Start Guide

Here's a quick bit of code to get the most recent trending videos on TikTok. There's more examples in the [examples](https://github.com/davidteather/TikTok-Api/tree/main/examples) directory.

**Note:** If you want to learn how to web scrape websites check my [free and open-source course for web scraping](https://github.com/davidteather/web-scraping-with-reverse-engineering)

```py
from TikTokApi import TikTokApi
import asyncio
import os

ms_token = os.environ.get("ms_token", None) # get your own ms_token from your cookies on tiktok.com

async def trending_videos():
    async with TikTokApi() as api:
        await api.create_sessions(ms_tokens=[ms_token], num_sessions=1, sleep_after=3, browser=os.getenv("TIKTOK_BROWSER", "chromium"))
        async for video in api.trending.videos(count=30):
            print(video)
            print(video.as_dict)

if __name__ == "__main__":
    asyncio.run(trending_videos())
```

To get more results, raise `count`. For example, `api.user(username="therock").videos(count=100)` requests pages until it has 100 videos or TikTok says there are no more.

Most people should leave `cursor` alone. It is TikTok's own value for the next page, not always an offset. Its format depends on the endpoint and can change.

To directly run the example scripts from the repository root, use the `-m` option on python.

```sh
python -m examples.trending_example
```

### A user's latest videos and comments

This prints a user's 10 latest videos with their view counts, then 20 comments from the newest one. An [`ms_token`](https://davidteather.github.io/TikTok-Api/ms-token.html) is optional.

```py
import asyncio
import os

from TikTokApi import TikTokApi
from TikTokApi.exceptions import TikTokException


async def latest_videos(username):
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[os.environ.get("ms_token")], num_sessions=1, sleep_after=3
        )

        videos = []
        try:
            async for video in api.user(username=username).videos(count=13):
                videos.append(video)
        except TikTokException as error:
            print(error)

        videos.sort(key=lambda video: video.create_time, reverse=True)
        for video in videos[:10]:
            print(video.id, video.create_time, int(video.stats["playCount"]))

        if not videos:
            print("TikTok returned no videos")
            return

        try:
            async for comment in videos[0].comments(count=20):
                print(comment.author.username, comment.likes_count, comment.text)
        except TikTokException as error:
            print(error)


if __name__ == "__main__":
    asyncio.run(latest_videos("therock"))
```

- **Pinned videos:** TikTok lists up to 3 of them first, even old ones. That's why this asks for 13 videos, sorts them by date and keeps 10.
- **Comments:** they come in TikTok's order, not by date, and without replies. Use `comment.replies()` for those.
- **Errors:** the script prints TikTok's errors and keeps the videos it already has. `EmptyResponseException` means TikTok refused the request or stopped partway. `InvalidResponseException` usually means the user or video isn't public or doesn't exist, but TikTok can send it for a real one too, so try again once. See [Troubleshooting](https://davidteather.github.io/TikTok-Api/troubleshooting.html).
- **Stats:** `video.stats` has `playCount` (views), `diggCount` (likes), `commentCount`, `shareCount` and `collectCount` (saves). The values can be text, so convert them with `int()`.
- **Everything else:** `.as_dict` has all the data TikTok sent, such as `video.as_dict.get("desc")` for the caption. Here is [a full video](https://gist.github.com/davidteather/7c30780bbc30772ba11ec9e0b909e99d). TikTok changes it from time to time, so use `.get()`.
