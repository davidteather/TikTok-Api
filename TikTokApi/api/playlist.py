from __future__ import annotations

from typing import TYPE_CHECKING, AsyncIterator, ClassVar, Optional

from ..exceptions import InvalidResponseException
from ..helpers import _get_data, _Pages, _with_details

if TYPE_CHECKING:
    from ..models import PlaylistDetails
    from ..tiktok import TikTokApi
    from .user import User
    from .video import Video


@_with_details("PlaylistDetails")
class Playlist:
    """
    A TikTok video playlist.

    Example:
        .. code-block:: python

            playlist = api.playlist(id='7426714779919797038')
    """

    parent: ClassVar[TikTokApi]

    id: Optional[str]
    """The ID of the playlist."""
    name: Optional[str]
    """The name of the playlist."""
    video_count: Optional[int]
    """The video count of the playlist."""
    creator: Optional[User]
    """The creator of the playlist."""
    cover_url: Optional[str]
    """The cover URL of the playlist."""
    as_dict: dict
    """The raw data associated with this Playlist."""

    if TYPE_CHECKING:
        details: PlaylistDetails
        """The playlist as typed fields, read from as_dict each time. Nothing is filled in for a
        playlist from api.playlist() until info() is called. Needs ``pip install "TikTokApi[models]"``."""

    def __init__(
        self,
        id: Optional[str] = None,
        data: Optional[dict] = None,
    ):
        """
        You must provide the playlist id or playlist data otherwise this
        will not function correctly.
        """

        if id is None and (data is None or data.get("id") is None):
            raise TypeError("You must provide id parameter.")

        self.id = id

        if data is not None:
            self.as_dict = data
            self.__extract_from_data()

    async def info(self, **kwargs) -> dict:
        """
        Returns a dictionary of information associated with this Playlist.

        Returns:
            dict: A dictionary of information associated with this Playlist.

        Raises:
            EmptyResponseException: If TikTok refuses the request.
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                playlist_data = await api.playlist(id='7426714779919797038').info()
        """

        id = getattr(self, "id", None)
        if not id:
            raise TypeError(
                "You must provide the playlist id when creating this class to use this method."
            )

        url_params = {
            "mixId": id,
        }

        resp = await self.parent.make_request(
            url="https://www.tiktok.com/api/mix/detail/",
            params=url_params,
            headers=kwargs.get("headers"),
            session_index=kwargs.get("session_index"),
        )

        if resp is None or not _get_data(resp, "mixInfo"):
            raise InvalidResponseException(resp, "TikTok returned an invalid response.")

        self.as_dict = resp["mixInfo"]
        self.__extract_from_data()
        return resp

    async def videos(self, count=30, cursor=0, **kwargs) -> AsyncIterator[Video]:
        """
        Returns the videos in this playlist.

        Args:
            count (int): The amount of videos you want returned.
            cursor (int): TikTok's own value for the next page. The format depends on the
                endpoint and can change. Most people should leave this alone and raise count.

        Returns:
            async iterator/generator: Yields TikTokApi.video objects.

        Raises:
            EmptyResponseException: If TikTok refuses the request, or sends 5 empty pages in a row.
                Everything found before that was already returned.
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                async for video in api.playlist(id='7426714779919797038').videos():
                    print(video.id)
        """
        id = getattr(self, "id", None)
        if id is None or id == "":
            await self.info(**kwargs)

        pages = _Pages(count, cursor)
        while pages.wants_more():
            params = {
                "mixId": id,
                "count": min(count, 30),
                "cursor": pages.cursor,
            }

            resp = await self.parent.make_request(
                url="https://www.tiktok.com/api/mix/item_list/",
                params=params,
                headers=kwargs.get("headers"),
                session_index=kwargs.get("session_index"),
            )

            for video in pages.read(resp, "itemList", "hasMore"):
                yield self.parent.video(data=video)

    def __extract_from_data(self):
        data = self.as_dict
        keys = data.keys()

        if "mixInfo" in keys:
            data = data["mixInfo"]

        self.id = data.get("id", None) or data.get("mixId", None)
        self.name = data.get("name", None) or data.get("mixName", None)
        self.video_count = data.get("videoCount", None)
        self.creator = self.parent.user(data=data.get("creator", {}))
        self.cover_url = data.get("cover", None)

        if None in [self.id, self.name, self.video_count, self.creator, self.cover_url]:
            self.parent.logger.error(
                f"Failed to create Playlist with data: {data}\nwhich has keys {data.keys()}"
            )

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        id = getattr(self, "id", None)
        return f"TikTokApi.playlist(id='{id}')"
