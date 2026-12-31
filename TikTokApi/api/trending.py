from __future__ import annotations

from typing import TYPE_CHECKING, AsyncIterator

from ..exceptions import InvalidResponseException
from ..helpers import _get_data
from .video import Video

if TYPE_CHECKING:
    from ..tiktok import TikTokApi


class Trending:
    """Contains static methods related to trending objects on TikTok."""

    parent: TikTokApi

    @staticmethod
    async def videos(count=30, **kwargs) -> AsyncIterator[Video]:
        """
        Returns Videos that are trending on TikTok.

        Args:
            count (int): The amount of videos you want returned.

        Returns:
            async iterator/generator: Yields TikTokApi.video objects.

        Raises:
            EmptyResponseException: If TikTok refuses the request.
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                async for video in api.trending.videos():
                    print(video.id)
        """
        found = 0
        while found < count:
            params = {
                "from_page": "fyp",
                "count": min(count, 30),
            }

            resp = await Trending.parent.make_request(
                url="https://www.tiktok.com/api/recommend/item_list/",
                params=params,
                headers=kwargs.get("headers"),
                session_index=kwargs.get("session_index"),
            )

            if resp is None:
                raise InvalidResponseException(
                    resp, "TikTok returned an invalid response."
                )

            for video in _get_data(resp, "itemList", found) or []:
                yield Trending.parent.video(data=video)
                found += 1
                if found >= count:
                    return

            if not found or not resp.get("hasMore", False):
                return
