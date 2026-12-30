from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from TikTokApi import TikTokApi, tiktok


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "ms_tokens, allowed, sent",
    [
        ("whole-token", {"whole-token"}, True),
        (["only-token"], {"only-token"}, True),
        (["first-token", "second-token"], {"first-token", "second-token"}, True),
        (None, {"page-token"}, False),
        ([None], {"page-token"}, False),
        ([], {"page-token"}, False),
        ("", {"page-token"}, False),
    ],
)
async def test_ms_tokens_accepts_a_string_or_a_list(
    monkeypatch, ms_tokens, allowed, sent
):
    page = MagicMock(url="https://www.tiktok.com", close=AsyncMock())
    page.evaluate = AsyncMock(return_value="value")
    page.mouse.move = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    context = MagicMock(add_cookies=AsyncMock(), close=AsyncMock())
    context.cookies = AsyncMock(
        return_value=[{"name": "msToken", "value": "page-token"}]
    )
    monkeypatch.setattr(
        tiktok,
        "async_playwright",
        lambda: MagicMock(start=AsyncMock(return_value=MagicMock(stop=AsyncMock()))),
    )

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=3,
            ms_tokens=ms_tokens,
            sleep_after=0,
            browser_context_factory=AsyncMock(return_value=context),
            page_factory=AsyncMock(return_value=page),
        )
        tokens = [session.ms_token for session in api.sessions]

    cookies = [
        cookie["value"]
        for call in context.add_cookies.await_args_list
        for cookie in call.args[0]
    ]
    assert len(tokens) == 3
    assert set(tokens) <= allowed
    assert cookies == (tokens if sent else [])
