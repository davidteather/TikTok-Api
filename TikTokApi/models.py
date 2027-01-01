"""Typed, read-only views of the data TikTok sent. They need Pydantic 2.5 or later, which ``pip install "TikTokApi[models]"`` adds."""

from __future__ import annotations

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
        info = data.get("userInfo") if isinstance(data, dict) else None
        if isinstance(info, dict):
            user = info.get("user")
            data = {
                **(user if isinstance(user, dict) else {}),
                "stats": info.get("statsV2") or info.get("stats"),
            }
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
        data = data if isinstance(data, dict) else {}
        info = data.get("musicInfo")
        if not isinstance(info, dict):
            info = {"music": data.get("music")}
        music = info.get("music")
        return super().from_raw_data(
            {
                **(music if isinstance(music, dict) else {}),
                "stats": info.get("stats"),
            }
        )
