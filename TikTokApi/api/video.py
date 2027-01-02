from __future__ import annotations

import asyncio
import builtins
import contextlib
import json
from collections.abc import Mapping
from datetime import datetime
from typing import TYPE_CHECKING, Any, AsyncIterator, ClassVar, Optional, Union

import httpx
import requests
from playwright.async_api import Error as PlaywrightError
from requests.utils import select_proxy

from .. import _secrets
from ..exceptions import InvalidResponseException
from ..helpers import (
    _clean_proxy,
    _get_data,
    _hiding_certificate_warnings,
    _httpx_proxy,
    _Pages,
    _request_options,
    _socks_session,
    _video_page,
    _with_details,
    extract_video_id_from_url,
    requests_cookie_to_playwright_cookie,
)

if TYPE_CHECKING:
    from ..models import VideoDetails
    from ..tiktok import TikTokApi
    from .comment import Comment
    from .hashtag import Hashtag
    from .sound import Sound
    from .user import User


def _get_proxy_and_limit(session, kwargs):
    if kwargs.get("proxy") is not None:
        return _clean_proxy(kwargs["proxy"]), {}
    proxy = getattr(session, "proxy", None)
    proxy = _clean_proxy(proxy if isinstance(proxy, (str, Mapping)) else None)
    if proxy and getattr(session, "_ignore_https_errors", False) is True:
        proxy = {**proxy, "ignore_https_errors": True}
    return proxy, {"timeout": (30, 60)} if proxy.get("server") else {}


def _fetch_info_page(url, proxy, headers, limit):
    """Blocking page fetch for info(); run via asyncio.to_thread."""
    with (
        _secrets.hiding_secrets(headers, proxy),
        _hiding_certificate_warnings(proxy),
    ):
        client = _socks_session(proxy) or requests
        options = {"headers": headers, **_request_options(proxy), **limit}
        r = client.get(_video_page(url), **options)
        page = getattr(r, "url", None)
        if page != _video_page(page):
            r = client.get(_video_page(page), **options)
        return r


def _fetch_video_bytes(address, other_addresses, proxy, headers, cookies, limit):
    """Blocking download for bytes(); run via asyncio.to_thread.

    Returns (content, refused): refused means every address answered with
    a refusal page, so the caller logs it and returns the first answer.
    """
    with (
        _secrets.hiding_secrets(headers, cookies, proxy),
        _hiding_certificate_warnings(proxy),
    ):
        client = _socks_session(proxy) or requests
        options: dict[str, Any] = {
            "headers": headers,
            "cookies": cookies,
            **(_request_options(proxy) if proxy else {}),
        }
        content = client.get(address, **options, **limit).content
        if not _is_refused(content):
            return content, False
        options["timeout"] = (30, 60)
        for other in other_addresses:
            with contextlib.suppress(Exception):
                other_content = client.get(other, **options).content
                if other_content[4:8] == b"ftyp":
                    return other_content, False
        return content, True


def _read_image_urls(video) -> list[str]:
    data: Any = getattr(video, "as_dict", None)
    urls = []
    with contextlib.suppress(KeyError, TypeError):
        for image in data["imagePost"]["images"]:
            with contextlib.suppress(KeyError, TypeError):
                links = image["imageURL"]["urlList"]
                urls += [
                    link
                    for link in links
                    if isinstance(link, str) and link.startswith("http")
                ][:1]
    return urls


def _get_addresses(video_data) -> list[Any]:
    play_address = video_data.get("playAddr")
    first = video_data.get("downloadAddr") or play_address
    files = [[play_address]]
    with contextlib.suppress(KeyError, TypeError):
        for quality in video_data["bitrateInfo"]:
            with contextlib.suppress(KeyError, TypeError):
                files.append([*reversed(quality["PlayAddr"]["UrlList"])])
    files.sort(key=lambda links: play_address not in links)
    others = dict.fromkeys(
        link
        for links in files
        for link in links
        if isinstance(link, str) and link.startswith("http") and link != first
    )
    return [first, *others][:5]


def _is_refused(data) -> bool:
    return isinstance(data, builtins.bytes) and (
        data[:99].lstrip()[:1] in (b"", b"<", b"{")
    )


@_with_details("VideoDetails", image_urls=_read_image_urls)
class Video:
    """
    A TikTok Video class

    Example:
        .. code-block:: python

            video = api.video(id='7041997751718137094')
    """

    parent: ClassVar[TikTokApi]

    id: Optional[str]
    """TikTok's ID of the Video"""
    url: Optional[str]
    """The URL of the Video"""
    create_time: Optional[datetime]
    """The creation time of the Video"""
    stats: Optional[dict]
    """TikTok's stats of the Video"""
    author: Optional[User]
    """The User who created the Video"""
    sound: Optional[Sound]
    """The Sound that is associated with the Video"""
    hashtags: Optional[list[Hashtag]]
    """A List of Hashtags on the Video"""
    as_dict: dict
    """The raw data associated with this Video."""

    if TYPE_CHECKING:
        details: VideoDetails
        """The video as typed fields, read from as_dict each time. Nothing is filled in for a
        video from api.video() until info() is called. Needs ``pip install "TikTokApi[models]"``."""
        image_urls: list[str]
        """The links to the images of a photo post, in order, read from as_dict each time. Empty for
        a normal video, and for a video from api.video() until info() is called."""

    def __init__(
        self,
        id: Optional[str] = None,
        url: Optional[str] = None,
        data: Optional[dict] = None,
        **kwargs,
    ):
        """
        You must provide the id or a valid url, else this will fail.
        """
        self.id = id
        self.url = url
        if data is not None:
            self.as_dict = data
            self.__extract_from_data()
        elif url is not None:
            i, session = self.parent._get_session(**kwargs)
            proxy, _ = _get_proxy_and_limit(session, kwargs)
            with (
                _secrets.hiding_secrets(session.headers, proxy),
                _hiding_certificate_warnings(proxy),
            ):
                self.id = extract_video_id_from_url(
                    url, headers=session.headers, proxy=proxy
                )

        if getattr(self, "id", None) is None:
            raise TypeError("You must provide id or url parameter.")

    @classmethod
    async def from_url(cls, url: str, **kwargs) -> Video:
        """
        Creates a video from its URL, like ``api.video(url=...)``, without holding up your other
        tasks while it looks up the ID. Links that redirect, such as ``https://m.tiktok.com/v/...``, work too.
        If your proxy needs ``ignore_https_errors``, your other tasks still wait.

        Example:
            .. code-block:: python

                video = await api.video.from_url('https://www.tiktok.com/@davidteathercodes/video/7074717081563942186')
                await video.info()
        """
        i, session = cls.parent._get_session(**kwargs)
        proxy, _ = _get_proxy_and_limit(session, kwargs)
        if proxy.get("ignore_https_errors"):
            return cls(url=url, **{**kwargs, "session_index": i})
        with _secrets.hiding_secrets(session.headers, proxy):
            video_id = await asyncio.to_thread(
                extract_video_id_from_url, url, headers=session.headers, proxy=proxy
            )
        video = cls(id=video_id)
        video.url = url
        return video

    async def info(self, **kwargs) -> dict:
        """
        Returns a dictionary of all data associated with a TikTok Video.

        The video needs its url to be set.

        Note: This is slow since it requires an HTTP request, avoid using this if possible.
        Note: TikTok's page for a photo link has no data, so this asks for the same post's video page.

        Returns:
            dict: A dictionary of all data associated with a TikTok Video.

        Raises:
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                url = "https://www.tiktok.com/@davidteathercodes/video/7106686413101468970"
                video_info = await api.video(url=url).info()
        """
        i, session = self.parent._get_session(**kwargs)
        if getattr(session, "_died", False):
            i, session = await self.parent._pick_session(**kwargs)
        proxy, limit = _get_proxy_and_limit(session, kwargs)
        if self.url is None:
            raise TypeError("To call video.info() you need to set the video's url.")

        r = await asyncio.to_thread(
            _fetch_info_page, self.url, proxy, session.headers, limit
        )
        if r.status_code != 200:
            raise InvalidResponseException(
                r.text, "TikTok returned an invalid response.", error_code=r.status_code
            )

        # Try SIGI_STATE first
        # extract tag <script id="SIGI_STATE" type="application/json">{..}</script>
        # extract json in the middle

        video_info = None
        start = r.text.find('<script id="SIGI_STATE" type="application/json">')
        if start != -1:
            start += len('<script id="SIGI_STATE" type="application/json">')
            end = r.text.find("</script>", start)

            if end == -1:
                raise InvalidResponseException(
                    r.text,
                    "TikTok returned an invalid response.",
                    error_code=r.status_code,
                )

            data = json.loads(r.text[start:end])
            video_info = data.get("ItemModule", {}).get(str(self.id))

        if video_info is None:
            # Try __UNIVERSAL_DATA_FOR_REHYDRATION__ next

            # extract tag <script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">{..}</script>
            # extract json in the middle

            start = r.text.find(
                '<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">'
            )
            if start == -1:
                raise InvalidResponseException(
                    r.text,
                    "TikTok returned an invalid response.",
                    error_code=r.status_code,
                )

            start += len(
                '<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">'
            )
            end = r.text.find("</script>", start)

            if end == -1:
                raise InvalidResponseException(
                    r.text,
                    "TikTok returned an invalid response.",
                    error_code=r.status_code,
                )

            data = json.loads(r.text[start:end])
            default_scope = data.get("__DEFAULT_SCOPE__", {})
            video_detail = default_scope.get("webapp.video-detail", {})
            if video_detail.get("statusCode", 0) != 0:  # assume 0 if not present
                raise InvalidResponseException(
                    r.text,
                    "TikTok returned an invalid response structure.",
                    error_code=r.status_code,
                )
            video_info = video_detail.get("itemInfo", {}).get("itemStruct")
            if video_info is None:
                raise InvalidResponseException(
                    r.text,
                    "TikTok returned an invalid response structure.",
                    error_code=r.status_code,
                )

        self.as_dict = video_info
        self.__extract_from_data()

        cookies = [requests_cookie_to_playwright_cookie(c) for c in r.cookies]

        try:
            await self.parent.set_session_cookies(session, cookies)
        except PlaywrightError:
            if self.parent._replace_session is None or not getattr(
                session, "_died", False
            ):
                raise
        return video_info

    async def bytes(
        self, stream: bool = False, **kwargs
    ) -> Union[builtins.bytes, AsyncIterator[builtins.bytes]]:
        """
        Returns the bytes of a TikTok Video.

        The video needs its data first. Call info() before this, or use a video that another method returned.

        Args:
            stream (bool): If True, returns an async iterator of chunks instead of all the bytes.

        Returns:
            bytes: The video file, or an async iterator of bytes if stream is True.

        Example:
            .. code-block:: python

                video = api.video(url='https://www.tiktok.com/@davidteathercodes/video/7074717081563942186')
                await video.info()
                video_bytes = await video.bytes()

                # Saving The Video
                with open('saved_video.mp4', 'wb') as output:
                    output.write(video_bytes)

                # Streaming (if stream=True)
                async for chunk in await video.bytes(stream=True):
                    print(len(chunk))
        """
        if getattr(self, "as_dict", None) is None:
            raise TypeError("You must call video.info() before video.bytes().")

        i, session = self.parent._get_session(**kwargs)
        if getattr(session, "_died", False):
            i, session = await self.parent._pick_session(**kwargs)
        proxy, limit = _get_proxy_and_limit(session, kwargs)
        address, *other_addresses = _get_addresses(self.as_dict.get("video", {}))
        no_video = "TikTok sent no video from any address of %s, so bytes() returns its first answer. Call info() to get new addresses."

        cookies = await self.parent.get_session_cookies(session)

        h = {
            **(session.headers or {}),
            "range": "bytes=0-",
            "accept-encoding": "identity;q=1, *;q=0",
            "referer": "https://www.tiktok.com/",
        }

        if stream:

            async def start_stream(opened, address, *chunk_size):
                httpx_proxy = _httpx_proxy(address, proxy)
                client = await opened.enter_async_context(
                    httpx.AsyncClient(
                        transport=httpx.AsyncHTTPTransport(
                            verify=not proxy.get("ignore_https_errors"),
                            proxy=httpx_proxy,
                        )
                        if httpx_proxy
                        else None,
                        cookies=cookies,
                        follow_redirects=True,
                        timeout=30,
                    )
                )
                response = await opened.enter_async_context(
                    client.stream("GET", address, headers=h)
                )
                chunks = aiter(response.aiter_bytes(*chunk_size))
                return await anext(chunks, None), chunks

            async def stream_bytes():
                with _secrets.hiding_secrets(h, cookies, proxy):
                    proxies = _request_options(proxy)["proxies"]
                    if (select_proxy(address, proxies) or "").startswith("socks4"):
                        yield await self.bytes(
                            session_index=i, proxy=kwargs.get("proxy")
                        )
                        return
                    async with contextlib.AsyncExitStack() as opened:
                        start, chunks = await start_stream(opened, address)
                        if _is_refused(start or b""):
                            for other in other_addresses:
                                with contextlib.suppress(Exception):
                                    other_start, other_chunks = await start_stream(
                                        opened, other, 65536
                                    )
                                    if other_start[4:8] == b"ftyp":
                                        start, chunks = other_start, other_chunks
                                        break
                            else:
                                self.parent.logger.error(no_video, self)
                        while start is not None:
                            yield start
                            start = await anext(chunks, None)

            return stream_bytes()
        else:
            content, refused = await asyncio.to_thread(
                _fetch_video_bytes, address, other_addresses, proxy, h, cookies, limit
            )
            if refused:
                self.parent.logger.error(no_video, self)
            return content

    def __extract_from_data(self) -> None:
        data = self.as_dict
        self.id = data["id"]

        timestamp = data.get("createTime", None)
        if timestamp is not None:
            try:
                timestamp = int(timestamp)
            except ValueError:
                pass

        self.create_time = (
            None if timestamp is None else datetime.fromtimestamp(timestamp)
        )
        self.stats = data.get("statsV2") or data.get("stats")

        author = data.get("author")
        if isinstance(author, str):
            self.author = self.parent.user(username=author)
        else:
            self.author = self.parent.user(data=author)
        self.sound = self.parent.sound(data=data)

        self.hashtags = [
            self.parent.hashtag(data=hashtag)
            for hashtag in data.get("challenges") or []
        ]

        if getattr(self, "id", None) is None:
            self.parent.logger.error(
                f"Failed to create Video with data: {data}\nwhich has keys {data.keys()}"
            )

    async def comments(self, count=20, cursor=0, **kwargs) -> AsyncIterator[Comment]:
        """
        Returns the comments of a TikTok Video.

        Parameters:
            count (int): The amount of comments you want returned.
            cursor (int): TikTok's own value for the next page. The format depends on the
                endpoint and can change. Most people should leave this alone and raise count.
                On 2026-12-29 it was 20 after a page with 15 comments, so it does not count
                the comments returned.

        Returns:
            async iterator/generator: Yields TikTokApi.comment objects.

        Raises:
            EmptyResponseException: If TikTok refuses the request, or sends 5 empty pages in a row.
                Everything found before that was already returned.
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                async for comment in api.video(id='7248300636498890011').comments():
                    print(comment.text)
        """
        pages = _Pages(count, cursor)
        while pages.wants_more():
            params = {
                "aweme_id": self.id,
                "count": 20,
                "cursor": pages.cursor,
            }

            resp = await self.parent.make_request(
                url="https://www.tiktok.com/api/comment/list/",
                params=params,
                headers=kwargs.get("headers"),
                session_index=kwargs.get("session_index"),
            )

            for video in pages.read(resp, "comments", "has_more"):
                yield self.parent.comment(data=video, video_id=self.id)

    async def related_videos(
        self, count: int = 30, cursor: int = 0, **kwargs
    ) -> AsyncIterator[Video]:
        """
        Returns related videos of a TikTok Video.

        Parameters:
            count (int): The amount of videos you want returned.
            cursor (int): Accepted but never sent to TikTok, so it has no effect.

        Returns:
            async iterator/generator: Yields TikTokApi.video objects.

        Example:
            .. code-block:: python

                async for video in api.video(id='7041997751718137094').related_videos():
                    print(video.id)
        """
        seen = set()
        while len(seen) < count:
            params = {
                "itemID": self.id,
                "count": 16,
            }

            resp = await self.parent.make_request(
                url="https://www.tiktok.com/api/related/item_list/",
                params=params,
                headers=kwargs.get("headers"),
                session_index=kwargs.get("session_index"),
            )

            if resp is None:
                raise InvalidResponseException(
                    resp, "TikTok returned an invalid response."
                )

            items = _get_data(resp, "itemList", seen) or []
            new = {v.get("id"): v for v in items if v.get("id") not in seen}
            if not new:
                return

            for video_id, video in new.items():
                yield self.parent.video(data=video)
                seen.add(video_id)
                if len(seen) >= count:
                    return

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return f"TikTokApi.video(id='{getattr(self, 'id', None)}')"
