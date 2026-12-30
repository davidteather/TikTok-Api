from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from TikTokApi import TikTokApi, tiktok


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "headless, options, sent",
    [
        (True, {}, {"user_agent": "Mozilla/5.0 Chrome/1.0"}),
        (
            True,
            {"locale": "en"},
            {"locale": "en", "user_agent": "Mozilla/5.0 Chrome/1.0"},
        ),
        (True, {"user_agent": "mine"}, {"user_agent": "mine"}),
        (False, {}, {}),
    ],
)
async def test_headless_chromium_uses_a_normal_user_agent(
    monkeypatch, headless, options, sent
):
    page = MagicMock(close=AsyncMock())
    page.evaluate = AsyncMock(return_value="Mozilla/5.0 HeadlessChrome/1.0")
    browser = MagicMock(new_page=AsyncMock(return_value=page), close=AsyncMock())
    playwright = MagicMock(stop=AsyncMock())
    playwright.chromium.launch = AsyncMock(return_value=browser)
    monkeypatch.setattr(
        tiktok,
        "async_playwright",
        lambda: MagicMock(start=AsyncMock(return_value=playwright)),
    )
    create_session = AsyncMock()
    monkeypatch.setattr(TikTokApi, "_TikTokApi__create_session", create_session)
    given = dict(options)

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1, headless=headless, context_options=options
        )

    assert create_session.await_args.kwargs["context_options"] == sent
    assert options == given
    assert page.close.await_count == browser.new_page.await_count
