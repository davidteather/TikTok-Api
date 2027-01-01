"""Typed, read-only views of the data TikTok sent. They need Pydantic 2.5 or later, which ``pip install "TikTokApi[models]"`` adds."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator
from pydantic.alias_generators import to_camel
from typing_extensions import Self


class TikTokModel(BaseModel):
    """A field is None when TikTok did not send it, or sent something unexpected."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        coerce_numbers_to_str=True,
        frozen=True,
        populate_by_name=True,
    )

    @field_validator("*", mode="wrap")
    @classmethod
    def _use_the_default_for_bad_values(cls, value, handler, info):
        try:
            return handler(value)
        except ValueError:
            return cls.model_fields[info.field_name].default

    @classmethod
    def from_raw_data(cls, data: Any) -> Self:
        """Reads the data of an ``as_dict``. It never raises for missing or unexpected fields."""
        return cls.model_validate(data if isinstance(data, dict) else {})


def _flatten(info: Any, item: str) -> dict:
    info = info if isinstance(info, dict) else {}
    fields = info.get(item)
    return {
        **(fields if isinstance(fields, dict) else {}),
        "stats": info.get("statsV2") or info.get("stats"),
    }


class UserStats(TikTokModel):
    """The counts on a user's profile."""

    follower_count: Optional[int] = None
    following_count: Optional[int] = None
    heart_count: Optional[int] = None
    """Likes on all of the user's videos."""
    video_count: Optional[int] = None


class UserDetails(TikTokModel):
    """The fields of a user's profile."""

    id: Optional[str] = None
    sec_uid: Optional[str] = None
    unique_id: Optional[str] = None
    """The username."""
    nickname: Optional[str] = None
    """The display name."""
    signature: Optional[str] = None
    """The bio."""
    verified: Optional[bool] = None
    private_account: Optional[bool] = None
    stats: UserStats = UserStats()
    """Only filled after :meth:`User.info() <TikTokApi.api.user.User.info>`."""

    @classmethod
    def from_raw_data(cls, data: Any) -> Self:
        if isinstance(data, dict) and "userInfo" in data:
            data = _flatten(data["userInfo"], "user")
        return super().from_raw_data(data)


class SoundStats(TikTokModel):
    """The counts on a sound's page."""

    video_count: Optional[int] = None


class SoundDetails(TikTokModel):
    """The fields of a sound."""

    id: Optional[str] = None
    title: Optional[str] = None
    author_name: Optional[str] = None
    album: Optional[str] = None
    duration: Optional[int] = None
    """The length in seconds."""
    original: Optional[bool] = None
    play_url: Optional[str] = None
    cover_large: Optional[str] = None
    stats: SoundStats = SoundStats()
    """Only filled after :meth:`Sound.info() <TikTokApi.api.sound.Sound.info>`."""

    @classmethod
    def from_raw_data(cls, data: Any) -> Self:
        if isinstance(data, dict):
            music = data.get("music")
            data = _flatten(
                {"music": music} if music else data.get("musicInfo"), "music"
            )
        return super().from_raw_data(data)


class HashtagStats(TikTokModel):
    """The counts on a hashtag's page."""

    video_count: Optional[int] = None
    view_count: Optional[int] = None


class HashtagDetails(TikTokModel):
    """The fields of a hashtag."""

    id: Optional[str] = None
    title: Optional[str] = None
    """The name, without the #."""
    desc: Optional[str] = None
    stats: HashtagStats = HashtagStats()
    """Only filled after :meth:`Hashtag.info() <TikTokApi.api.hashtag.Hashtag.info>`."""

    @classmethod
    def from_raw_data(cls, data: Any) -> Self:
        if isinstance(data, dict) and "challengeInfo" in data:
            data = _flatten(data["challengeInfo"], "challenge")
        return super().from_raw_data(data)


class VideoStats(TikTokModel):
    """The counts on a video."""

    play_count: Optional[int] = None
    digg_count: Optional[int] = None
    """Likes."""
    comment_count: Optional[int] = None
    share_count: Optional[int] = None
    collect_count: Optional[int] = None
    """Times people added the video to their favorites."""
    repost_count: Optional[int] = None


class VideoDetails(TikTokModel):
    """The fields of a video. Its author, sound and hashtags have their own ``details``."""

    id: Optional[str] = None
    desc: Optional[str] = None
    """The caption."""
    create_time: Optional[datetime] = None
    """In UTC. The older ``video.create_time`` is the same moment in your computer's time zone,
    without saying so."""
    stats: VideoStats = VideoStats()

    @classmethod
    def from_raw_data(cls, data: Any) -> Self:
        if isinstance(data, dict):
            data = {**data, "stats": data.get("statsV2") or data.get("stats")}
        return super().from_raw_data(data)


class CommentDetails(TikTokModel):
    """The fields of a comment or a reply."""

    cid: Optional[str] = None
    """The ID of the comment."""
    text: Optional[str] = None
    create_time: Optional[datetime] = None
    """In UTC."""
    digg_count: Optional[int] = None
    """Likes."""
    reply_comment_total: Optional[int] = None
    """Replies to the comment. TikTok does not send it for a reply."""
    reply_id: Optional[str] = None
    """The ID of the comment that a reply belongs to, or "0" if it is not a reply."""
    aweme_id: Optional[str] = None
    """The ID of the video."""


class PlaylistDetails(TikTokModel):
    """The fields of a playlist. Its creator has its own ``details``."""

    id: Optional[str] = None
    name: Optional[str] = None
    cover: Optional[str] = None
    """The address of the cover image."""
    video_count: Optional[int] = None

    @classmethod
    def from_raw_data(cls, data: Any) -> Self:
        if isinstance(data, dict):
            data = data.get("mixInfo", data)
        if isinstance(data, dict):
            data = {
                **data,
                "id": data.get("id") or data.get("mixId"),
                "name": data.get("name") or data.get("mixName"),
            }
        return super().from_raw_data(data)
