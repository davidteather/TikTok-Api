import asyncio
import os

from TikTokApi import TikTokApi
from TikTokApi.exceptions import TikTokException


async def latest_videos(username):
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[os.environ.get("ms_token")], num_sessions=1, sleep_after=3
        )

        videos = []
        try:
            async for video in api.user(username=username).videos(count=13):
                videos.append(video)
        except TikTokException as error:
            print(error)

        videos.sort(key=lambda video: video.create_time, reverse=True)
        for video in videos[:10]:
            print(video.id, video.create_time, int(video.stats["playCount"]))

        if not videos:
            print("TikTok returned no videos")
            return

        try:
            async for comment in videos[0].comments(count=20):
                print(comment.author.username, comment.likes_count, comment.text)
        except TikTokException as error:
            print(error)


if __name__ == "__main__":
    asyncio.run(latest_videos("therock"))
