from __future__ import annotations

import json
from pathlib import Path

import pytest

from TikTokApi import TikTokApi


def load(name: str) -> dict:
    return json.loads((Path(__file__).parent / "fixtures" / f"{name}.json").read_text())


class FakeRequester:
    def __init__(self, pages):
        self.pages = list(pages)
        self.calls: list[dict] = []

    async def __call__(self, url, headers=None, params=None, **kwargs):
        assert url.endswith("/"), "TikTok's page only signs URLs that end in a slash"
        self.calls.append({"url": url, "params": params, "kwargs": kwargs})
        if not self.pages:
            raise AssertionError("requested more pages than the test expected")
        return self.pages.pop(0)

    @property
    def call_count(self) -> int:
        return len(self.calls)


@pytest.fixture
def api_with_fake_request():
    api = TikTokApi()

    def set_pages(pages) -> FakeRequester:
        fake = FakeRequester(pages)
        api.make_request = fake
        return fake

    return api, set_pages
