import asyncio
import os

from TikTokApi import TikTokApi

video_id = 7248300636498890011
ms_token = os.environ.get("ms_token", None)  # set your own ms_token


async def get_comments():
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[ms_token],
            num_sessions=1,
            sleep_after=3,
            browser=os.getenv("TIKTOK_BROWSER", "chromium"),
        )
        video = api.video(id=video_id)
        async for comment in video.comments(count=30):
            print(comment.author.username, comment.text)
            async for reply in comment.replies(count=5):
                print("   ", reply.author.username, reply.text)


if __name__ == "__main__":
    asyncio.run(get_comments())
