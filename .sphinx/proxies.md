---
myst:
  html_meta:
    description: Send TikTokApi sessions through proxies with the ProxyProviders package.
---

# Proxies

TikTok often refuses requests from servers and from networks that send a lot of them. A proxy sends your sessions through a different address. It can help, but it is not a guaranteed fix.

## Use a proxy provider

TikTokApi works with [ProxyProviders](https://go.dteather.com/proxyproviders?src=tiktokapi&placement=docs), which is installed with it. This example uses [Webshare](https://go.dteather.com/webshare?src=tiktokapi&placement=docs) (affiliate link):

```python
import os

from proxyproviders import Webshare
from TikTokApi import TikTokApi

provider = Webshare(api_key=os.environ["WEBSHARE_API_KEY"])

async with TikTokApi() as api:
    await api.create_sessions(
        num_sessions=3,
        proxy_provider=provider,
    )
```

Each session gets one proxy and keeps it. To change how they are chosen, pass `proxy_algorithm`:

```python
from proxyproviders.algorithms import Random

await api.create_sessions(num_sessions=3, proxy_provider=provider, proxy_algorithm=Random())
```

The [ProxyProviders docs](https://go.dteather.com/proxyproviders-docs?src=tiktokapi&placement=docs) list the other providers and algorithms.

## Use your own proxies

`proxies` takes a list of [Playwright proxy settings](https://playwright.dev/python/docs/network#http-proxy). It is deprecated, so prefer `proxy_provider` in new code. You can't use both. Each session picks one from the list at random.

```python
await api.create_sessions(
    num_sessions=1,
    proxies=[{"server": "http://proxy.example.com:8080", "username": "user", "password": "pass"}],
)
```

## Known gaps

`api.video(url=...)`, `video.info()` and `video.bytes()` connect directly instead of through the browser, and **they ignore the session's proxy**. TikTok sees your own address for these three. This is tracked in [#1325](https://github.com/davidteather/TikTok-Api/issues/1325).

## Which kind to buy

My [lesson on proxies](https://go.dteather.com/everything-web-scraping-proxies?src=tiktokapi&placement=docs) explains the difference between datacenter and residential proxies. I've personally had success with [Webshare's residential proxies](https://go.dteather.com/webshare?src=tiktokapi&placement=docs) (affiliate link), but you might have success on their free datacenter IPs or a cheaper competitor.
