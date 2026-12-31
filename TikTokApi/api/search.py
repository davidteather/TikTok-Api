from __future__ import annotations

from typing import TYPE_CHECKING, AsyncIterator

from ..exceptions import InvalidResponseException
from ..helpers import _count_empty_page, _get_data
from .user import User

if TYPE_CHECKING:
    from ..tiktok import TikTokApi


class Search:
    """Contains methods about searching TikTok for a phrase."""

    parent: TikTokApi

    @classmethod
    async def users(
        cls, search_term, count=10, cursor=0, **kwargs
    ) -> AsyncIterator[User]:
        """
        Searches for users.

        Note: If this returns nothing, try an ms_token from a browser that has already searched on TikTok.

        Args:
            search_term (str): The phrase you want to search for.
            count (int): The amount of users you want returned.
            cursor (int): TikTok's own value for the next page. The format depends on the
                endpoint and can change. Most people should leave this alone and raise count.
                On 2026-12-29 it was a running count (10, 20, 30).

        Returns:
            async iterator/generator: Yields TikTokApi.user objects.

        Raises:
            EmptyResponseException: If TikTok refuses the request, or sends 5 empty pages in a row.
                Everything found before that was already returned.
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                async for user in api.search.users('david teather'):
                    print(user.username)
        """
        async for user in cls.search_type(
            search_term, "user", count=count, cursor=cursor, **kwargs
        ):
            yield user

    @classmethod
    async def search_type(
        cls, search_term, obj_type, count=10, cursor=0, **kwargs
    ) -> AsyncIterator:
        """
        Searches for a specific type of object. But you shouldn't use this directly, use the other methods.

        Note: If this returns nothing, try an ms_token from a browser that has already searched on TikTok.
        Note: Only user search is supported. The Examples page searches for videos with make_request().

        Args:
            search_term (str): The phrase you want to search for.
            obj_type (str): The type of object you want to search for (user)
            count (int): The amount of users you want returned.
            cursor (int): TikTok's own value for the next page. The format depends on the
                endpoint and can change. Most people should leave this alone and raise count.

        Returns:
            async iterator/generator: Yields TikTokApi.user objects.

        Raises:
            EmptyResponseException: If TikTok refuses the request, or sends 5 empty pages in a row.
                Everything found before that was already returned.
            InvalidResponseException: If TikTok returns an invalid response, or one we don't understand.

        Example:
            .. code-block:: python

                async for user in api.search.search_type('david teather', 'user'):
                    print(user.username)
        """
        found = 0
        empty_pages = 0
        search_id = ""
        while found < count:
            params = {
                "keyword": search_term,
                "cursor": cursor,
                "from_page": "search",
                "web_search_code": """{"tiktok":{"client_params_x":{"search_engine":{"ies_mt_user_live_video_card_use_libra":1,"mt_search_general_user_live_card":1}},"search_server":{}}}""",
            }

            if search_id != "":
                params["search_id"] = search_id

            resp = await cls.parent.make_request(
                url=f"https://www.tiktok.com/api/search/{obj_type}/full/",
                params=params,
                headers=kwargs.get("headers"),
                session_index=kwargs.get("session_index"),
            )

            if resp is None:
                raise InvalidResponseException(
                    resp, "TikTok returned an invalid response."
                )

            items = _get_data(resp, f"{obj_type}_list", found) or []
            if obj_type == "user":
                for user in items:
                    sec_uid = user.get("user_info").get("sec_uid")
                    uid = user.get("user_info").get("uid")
                    username = user.get("user_info").get("unique_id")
                    yield cls.parent.user(
                        sec_uid=sec_uid, user_id=uid, username=username
                    )
                    found += 1
                    if found >= count:
                        return
            elif obj_type == "item":
                for video in items:
                    yield cls.parent.video(data=video)
                    found += 1
                    if found >= count:
                        return

            if not found or not resp.get("has_more", False):
                return

            empty_pages = 0 if items else _count_empty_page(resp, empty_pages, found)

            cursor = resp.get("cursor")
            search_id = resp.get("rid", "")
