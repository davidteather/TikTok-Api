from __future__ import annotations

from typing import TYPE_CHECKING, AsyncIterator, ClassVar, Optional

from TikTokApi.exceptions import InvalidResponseException
from TikTokApi.helpers import _count_empty_page, _get_data

if TYPE_CHECKING:
    from ..tiktok import TikTokApi
    from .user import User


class Comment:
    """
    A TikTok Comment.

    A comment that is a sticker arrives with ``text`` set to ``"[Sticker]"``,
    sometimes followed by other text the commenter added. TikTok's web
    comment endpoint does not include the sticker image or a URL for it, so
    there is no sticker asset to retrieve from the comment data. Use
    :attr:`is_sticker` to recognise these comments.

    Example:
        .. code-block:: python

            async for comment in video.comments():
                print(comment.text)
                print(comment.as_dict)
    """

    parent: ClassVar[TikTokApi]

    id: str
    """The id of the comment"""
    author: User
    """The author of the comment"""
    text: str
    """The contents of the comment"""
    likes_count: int
    """The amount of likes of the comment"""
    video_id: Optional[str]
    """The ID of the video this comment is on. Needed by replies()"""
    as_dict: dict
    """The raw data associated with this comment"""

    def __init__(self, data: Optional[dict] = None, video_id: Optional[str] = None):
        self.video_id = video_id
        if data is not None:
            self.as_dict = data
            self.__extract_from_data()

    @property
    def is_sticker(self) -> bool:
        """Whether this comment is a sticker.

        TikTok reports a sticker comment with ``text`` starting with the
        ``"[Sticker]"`` placeholder, and does not include the sticker image
        or a URL for it in the comment data.
        """
        return (getattr(self, "text", "") or "").lstrip().startswith("[Sticker]")

    def __extract_from_data(self):
        self.id = self.as_dict["cid"]
        self.text = self.as_dict["text"]

        usr = self.as_dict["user"]
        self.author = self.parent.user(
            user_id=usr["uid"],
            username=usr.get("unique_id"),
            sec_uid=usr.get("sec_uid"),
        )
        self.likes_count = self.as_dict["digg_count"]

    async def replies(self, count=20, cursor=0, **kwargs) -> AsyncIterator[Comment]:
        """
        Returns the replies to a comment.

        Args:
            count (int): The amount of replies you want returned.
            cursor (int): TikTok's own value for the next page. The format depends on the
                endpoint and can change. Most people should leave this alone and raise count.

        Returns:
            async iterator/generator: Yields TikTokApi.comment objects.

        Raises:
            TypeError: If the comment was created without a video_id.
            EmptyResponseException: If TikTok refuses the request, or sends 5 empty pages in a row.
                Everything found before that was already returned.
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                async for comment in api.video(id='7041997751718137094').comments():
                    async for reply in comment.replies(count=5):
                        print(reply.text)
        """
        if self.video_id is None:
            raise TypeError(
                "You must provide the video_id when creating this class to use this method."
            )

        found = 0
        empty_pages = 0

        while found < count:
            params = {
                "count": 20,
                "cursor": cursor,
                "item_id": self.video_id,
                "comment_id": self.id,
            }

            resp = await self.parent.make_request(
                url="https://www.tiktok.com/api/comment/list/reply/",
                params=params,
                headers=kwargs.get("headers"),
                session_index=kwargs.get("session_index"),
            )

            if resp is None:
                raise InvalidResponseException(
                    resp, "TikTok returned an invalid response."
                )

            items = _get_data(resp, "comments", found) or []
            for comment in items:
                yield self.parent.comment(data=comment, video_id=self.video_id)
                found += 1
                if found >= count:
                    return

            if not found or not resp.get("has_more", False):
                return

            empty_pages = 0 if items else _count_empty_page(resp, empty_pages, found)

            cursor = resp.get("cursor")

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        id = getattr(self, "id", None)
        text = getattr(self, "text", None)
        return f"TikTokApi.comment(comment_id='{id}', text='{text}')"
