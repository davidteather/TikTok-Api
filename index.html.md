# TikTokApi

An unofficial Python library for reading public data from TikTok: users, videos, comments, hashtags, sounds, playlists and trending.

[![DOI](https://zenodo.org/badge/188710490.svg)](https://zenodo.org/badge/latestdoi/188710490) [![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white&style=flat-square)](https://www.linkedin.com/in/davidteather/) [![Sponsor Me](https://img.shields.io/static/v1?label=Sponsor&message=%E2%9D%A4&logo=GitHub)](https://github.com/sponsors/davidteather) [![GitHub release (latest by date)](https://img.shields.io/github/v/release/davidteather/TikTok-Api)](https://github.com/davidteather/TikTok-Api/releases) [![GitHub](https://img.shields.io/github/license/davidteather/TikTok-Api)](https://github.com/davidteather/TikTok-Api/blob/main/LICENSE) [![Downloads](https://pepy.tech/badge/tiktokapi)](https://pypi.org/project/TikTokApi/) ![](https://visitor-badge.laobi.icu/badge?page_id=davidteather.TikTok-Api) [![Support Server](https://img.shields.io/discord/783108952111579166.svg?color=7289da&logo=discord&style=flat-square)](https://discord.gg/yyPhbfma6f)

It is **read-only**. It can't post, log in, or read anything you couldn't see on TikTok.com while logged out. It is free and [MIT licensed](https://github.com/davidteather/TikTok-Api/blob/main/LICENSE).

## Sponsors

These sponsors have paid to be placed here or are my own affiliate links which I may earn a commission from, and beyond that I do not have any affiliation with them. The TikTokAPI package will always be free and open-source. If you wish to be a sponsor of this project check out my [GitHub sponsors page](https://github.com/sponsors/davidteather). The [sponsor guide](https://github.com/davidteather/TikTok-Api/blob/main/.agents/skills/add-sponsor/SKILL.md) explains the price and process.

* [TikApi](https://tikapi.io/?ref=davidteather): TikAPI is a paid TikTok API service providing a full out-of-the-box solution, making life easier for developers — trusted by 500+ companies.
* [Ensemble Data](https://www.ensembledata.com/?utm_source=github&utm_medium=githubpage&utm_campaign=david_thea_github&utm_id=david_thea_github): EnsembleData is the leading API provider for scraping Tiktok, Instagram, Youtube, and more. Trusted by the major influencer marketing and social media listening platforms.
* [Importly](https://www.importly.io/?utm_source=tiktok-api&utm_medium=sponsorship&utm_campaign=library-readme): Getting blocked on your server? Importly downloads videos, transcripts and metadata from TikTok, YouTube and 1,000+ other sites through one API. Free to try.
* [TikHub API](https://tikhub.io/?utm_source=github&utm_medium=readme&utm_campaign=tiktok_api&ref=github_davidteather_tiktokapi): TikHub API Marketplace offers 1,400+ API endpoints across 15+ social platforms, including TikTok, Instagram, Threads, X, Reddit, etc., for just $1 per 1,000 requests.
* [Webshare Proxies](https://go.dteather.com/webshare?src=tiktokapi&placement=readme): Cheap, Reliable Proxies: Supercharge your web scraping with fast, reliable proxies. Try 10 free datacenter proxies today!

## Get started

```sh
pip install TikTokApi
python -m playwright install chromium
```

```python
import asyncio

from TikTokApi import TikTokApi


async def main():
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1, sleep_after=3)
        async for video in api.trending.videos(count=5):
            print(video.id, video.author.username)


asyncio.run(main())
```

[Quick start](quickstart.html.md) explains each line.

#### WARNING
TikTok still refuses some requests, and results vary between runs. You will see an `EmptyResponseException` or a loop that returns nothing. It is a known problem, tracked in [#1324](https://github.com/davidteather/TikTok-Api/issues/1324). [Troubleshooting](troubleshooting.html.md) covers what you can try.

## Where to go next

* **New here?** [Install](install.html.md), then [Quick start](quickstart.html.md).
* **Know what you want to read?** Copy a script from [Examples](examples.html.md), or look up the class in the [API reference](TikTokApi.api.html.md).
* **Something broke?** Check the [status page](status.html.md), then [Troubleshooting](troubleshooting.html.md).
* **Wondering if it can do something?** The [FAQ](faq.html.md) has short answers.
* **New to web scraping?** I made a [free course](https://go.dteather.com/everything-web-scraping?src=tiktokapi&placement=docs).
* **Want TikTok Live events?** This library doesn't read them, but [this video](https://www.youtube.com/watch?v=307ijmA3_lc) shows how.
* **Using a coding agent?** Give it [llms.txt](llms.txt). Every page also has a Markdown version, from the **Copy page** button or by changing `.html` to `.md` in its URL.

<a id="how-to-support-the-project"></a>

## Support the project

* Star the [GitHub repository](https://github.com/davidteather/TikTok-Api) or [sponsor it](https://github.com/sponsors/davidteather).
* Ask questions on [Discord](https://discord.gg/yyPhbfma6f) and report bugs on [GitHub](https://github.com/davidteather/TikTok-Api/issues). Pull requests are welcome.
* Tell me what you're building on [LinkedIn](https://www.linkedin.com/in/davidteather/). I like hearing what people use it for.

## Cite it

Report the version you used and the date you collected the data. `pip show TikTokApi` prints the version. The DOI is [10.5281/zenodo.6842316](https://doi.org/10.5281/zenodo.6842316).

```bibtex
@software{teather_tiktokapi,
  author  = {Teather, David},
  title   = {TikTokAPI},
  year    = {YEAR OF THAT VERSION},
  url     = {https://github.com/davidteather/tiktok-api},
  doi     = {10.5281/zenodo.6842316},
  version = {VERSION YOU USED}
}
```
