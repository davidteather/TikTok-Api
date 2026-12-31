from __future__ import annotations

from TikTokApi import helpers


def test_extract_video_id_passes_timeout(monkeypatch):
    captured: dict = {}

    class FakeResponse:
        url = "https://www.tiktok.com/@user/video/6829267836783971589?lang=en"

    def fake_head(client, url, **kwargs):
        captured.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(helpers.httpx.Client, "head", fake_head)

    video_id = helpers.extract_video_id_from_url("https://vm.tiktok.com/abc/")

    assert video_id == "6829267836783971589"
    assert captured["timeout"] == 10
