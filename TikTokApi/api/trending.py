from __future__ import annotations

from typing import TYPE_CHECKING, AsyncIterator

from ..exceptions import InvalidResponseException as InvalidResponseException
from ..helpers import _Pages
from .video import Video

if TYPE_CHECKING:
    from ..tiktok import TikTokApi


class Trending:
    """Contains methods related to trending objects on TikTok."""

    parent: TikTokApi

    @classmethod
    async def videos(cls, count=30, **kwargs) -> AsyncIterator[Video]:
        """
        Returns Videos that are trending on TikTok.

        Args:
            count (int): The amount of videos you want returned.

        Returns:
            async iterator/generator: Yields TikTokApi.video objects.

        Raises:
            EmptyResponseException: If TikTok refuses the request, or sends 5 empty pages in a row.
                Everything found before that was already returned.
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                async for video in api.trending.videos():
                    print(video.id)
        """
        pages = _Pages(count)
        while pages.wants_more():
            params = {
                "from_page": "fyp",
                "count": min(count, 30),
            }

            resp = await cls.parent.make_request(
                url="https://www.tiktok.com/api/recommend/item_list/",
                params=params,
                headers=kwargs.get("headers"),
                session_index=kwargs.get("session_index"),
            )

            for video in pages.read(resp, "itemList", "hasMore"):
                yield cls.parent.video(data=video)
