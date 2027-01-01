from __future__ import annotations

from typing import TYPE_CHECKING, AsyncIterator, ClassVar, Optional

from ..exceptions import InvalidResponseException
from ..helpers import _can_read_details, _get_data, _Pages, _read_details

if TYPE_CHECKING:
    from ..models import SoundDetails
    from ..tiktok import TikTokApi
    from .user import User
    from .video import Video


class Sound:
    """
    A TikTok Sound/Music/Song.

    Example:
        .. code-block:: python

            sound = api.sound(id='7016547803243022337')
    """

    parent: ClassVar[TikTokApi]

    id: str
    """TikTok's ID for the sound"""
    title: Optional[str]
    """The title of the song."""
    author: Optional[User]
    """The author of the song (if it exists)"""
    duration: Optional[int]
    """The duration of the song in seconds."""
    original: Optional[bool]
    """Whether the song is original or not."""

    if TYPE_CHECKING:
        details: SoundDetails
        """The sound as typed fields, read from as_dict each time. All of them are None for a
        sound from api.sound() until info() is called. Needs ``pip install "TikTokApi[models]"``."""
    else:

        def __getattribute__(self, name):
            try:
                return super().__getattribute__(name)
            except AttributeError:
                if not _can_read_details(self, name):
                    raise
            return _read_details(self, "SoundDetails")

    def __init__(self, id: Optional[str] = None, data: Optional[dict] = None):
        """
        You must provide the id of the sound or it will not work.
        """
        if data is not None:
            self.as_dict = data
            self.__extract_from_data()
        elif id is None:
            raise TypeError("You must provide id parameter.")
        else:
            self.id = id

    async def info(self, **kwargs) -> dict:
        """
        Returns all information sent by TikTok related to this sound.

        Returns:
            dict: The raw data returned by TikTok.

        Raises:
            EmptyResponseException: If TikTok refuses the request.
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                sound_info = await api.sound(id='7016547803243022337').info()
        """

        id = getattr(self, "id", None)
        if not id:
            raise TypeError(
                "You must provide the id when creating this class to use this method."
            )

        url_params = {
            "musicId": id,
        }

        resp = await self.parent.make_request(
            url="https://www.tiktok.com/api/music/detail/",
            params=url_params,
            headers=kwargs.get("headers"),
            session_index=kwargs.get("session_index"),
        )

        if resp is None:
            raise InvalidResponseException(resp, "TikTok returned an invalid response.")

        _get_data(resp, "musicInfo")
        self.as_dict = resp
        self.__extract_from_data()
        return resp

    async def videos(self, count=30, cursor=0, **kwargs) -> AsyncIterator[Video]:
        """
        Returns Video objects of videos created with this sound.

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

                async for video in api.sound(id='7016547803243022337').videos():
                    print(video.id)
        """
        id = getattr(self, "id", None)
        if id is None:
            raise TypeError(
                "You must provide the id when creating this class to use this method."
            )

        pages = _Pages(count, cursor)
        while pages.wants_more():
            params = {
                "musicID": id,
                "count": 30,
                "cursor": pages.cursor,
            }

            resp = await self.parent.make_request(
                url="https://www.tiktok.com/api/music/item_list/",
                params=params,
                headers=kwargs.get("headers"),
                session_index=kwargs.get("session_index"),
            )

            for video in pages.read(resp, "itemList", "hasMore"):
                yield self.parent.video(data=video)

    def __extract_from_data(self):
        data = self.as_dict
        keys = data.keys()

        if "musicInfo" in keys:
            author = data["musicInfo"].get("author")
            if isinstance(author, dict):
                self.author = self.parent.user(data=author)
            elif isinstance(author, str):
                self.author = self.parent.user(username=author)

            if data["musicInfo"].get("music"):
                self.title = data["musicInfo"].get("music").get("title")
                self.id = data["musicInfo"].get("music").get("id")
                self.original = data["musicInfo"].get("music").get("original")
                self.play_url = data["musicInfo"].get("music").get("playUrl")
                self.cover_large = data["musicInfo"].get("music").get("coverLarge")
                self.duration = data["musicInfo"].get("music").get("duration")

        if data.get("music"):
            self.title = data["music"].get("title")
            self.id = data["music"].get("id")
            self.original = data["music"].get("original")
            self.play_url = data["music"].get("playUrl")
            self.cover_large = data["music"].get("coverLarge")
            self.duration = data["music"].get("duration")

        if "stats" in keys:
            self.stats = data.get("stats")

        if getattr(self, "id", None) is None and "liveRoomInfo" not in keys:
            self.parent.logger.error(f"Failed to create Sound with data: {data}\n")

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return f"TikTokApi.sound(id='{getattr(self, 'id', None)}')"
