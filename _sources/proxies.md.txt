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

## Video downloads

`api.video(url=...)`, `api.video.from_url()` (newer than 7.6.0), `video.info()` and `video.bytes()` connect outside the browser, but they also use the proxy you gave `create_sessions()`. In 7.5.0 and earlier they ignored it and used your own address.

They don't know about a proxy you set in your own `browser_context_factory` or with Chromium's `--proxy-server`. Pass that one to each call with `proxy=`, or your own address is used.

Video files are large, so they can use a lot of paid proxy traffic. To download one without the session's proxy, pass an empty proxy:

```python
video_bytes = await video.bytes(proxy={})
```

These calls ignore Playwright's `bypass` setting, so they use the proxy for every address. With a `socks4` proxy, `video.bytes(stream=True)` works like `video.bytes()`: you get the whole video in one piece, and other tasks wait for it.

If the proxy stops answering, `video.info()` and `video.bytes()` raise a `requests` error after 30 seconds while connecting, or after 60 seconds without data. `video.bytes(stream=True)` raises an `httpx` error after 30 seconds, but a silent `socks5` proxy can keep it waiting.

Some proxies replace TikTok's certificate with their own. If yours does, either pass `context_options={"ignore_https_errors": True}` to `create_sessions()` (the Chromium argument `--ignore-certificate-errors` does the same), or set `REQUESTS_CA_BUNDLE` to the proxy's certificate file. `video.bytes(stream=True)` reads `SSL_CERT_FILE` instead. With `ignore_https_errors`, `api.video.from_url()` works like `api.video(url=...)`: other tasks wait for it.

## Which kind to buy

My [lesson on proxies](https://go.dteather.com/everything-web-scraping-proxies?src=tiktokapi&placement=docs) explains the difference between datacenter and residential proxies. I've personally had success with [Webshare's residential proxies](https://go.dteather.com/webshare?src=tiktokapi&placement=docs) (affiliate link), but you might have success on their free datacenter IPs or a cheaper competitor.
