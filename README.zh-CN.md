# 非官方 TikTok Python API

这是一个针对 TikTok.com 的非官方 Python API 封装。使用此 API，你可以获取热门内容、抓取特定用户信息等更多数据。

[![DOI](https://zenodo.org/badge/188710490.svg)](https://zenodo.org/badge/latestdoi/188710490) [![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/davidteather/) [![YouTube](https://img.shields.io/badge/YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/c/DavidTeather) [![Discord](https://img.shields.io/discord/783108952111579166?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/yyPhbfma6f)

本 API 旨在从 TikTok 上“获取数据”。它不能用于代表用户在 TikTok 上“发布或上传”内容。它不支持任何需要用户身份验证的路由；如果你无法在“未登录状态”下通过浏览器完成的操作，这个库也无法完成。

## 赞助商

以下赞助商为展示位付费，或为我个人的联盟推广链接（可能会获得佣金）。除此之外，我与他们没有任何其他关联。TikTokAPI 包将始终保持免费、开源。若你希望赞助本项目，请查看我的 [GitHub Sponsors 页面](https://github.com/sponsors/davidteather)。价格和流程请见[赞助指南（英文）](https://github.com/davidteather/TikTok-Api/blob/main/.agents/skills/add-sponsor/SKILL.md)。

<div align="center">
    <a href="https://tikapi.io/?ref=davidteather" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/tikapi.png" width="100" alt="TikApi">
        <div>
            <b>TikAPI</b> 是一项付费的 TikTok API 服务，提供开箱即用的完整解决方案，让开发更轻松——已被 500+ 公司信任。
        </div>
    </a>
    <br>
    <a href="https://www.ensembledata.com/?utm_source=github&utm_medium=githubpage&utm_campaign=david_thea_github&utm_id=david_thea_github" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/EnsembleData.png" width="100" alt="Ensemble Data">
        <b></b>
        <div>
         <b>EnsembleData</b> 是领先的 API 提供商，支持抓取 TikTok、Instagram、YouTube 等平台。<br> 被主流的网红营销与社交媒体监测平台所信任。
        </div>
    </a>
    <br>
    <a href="https://www.importly.io/?utm_source=tiktok-api&utm_medium=sponsorship&utm_campaign=library-readme&utm_content=zh-cn" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/importly.png" width="100" alt="Importly">
        <b></b>
        <div>
         <b>在服务器上被拦截？</b> Importly 通过一个 API，从 TikTok、YouTube 等 1,000+ 个网站下载视频、字幕文本和元数据。免费试用。
        </div>
    </a>
    <br>
    <a href="https://tikhub.io/?utm_source=github&utm_medium=readme&utm_campaign=tiktok_api&ref=github_davidteather_tiktokapi" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/tikhub.png" width="100" alt="TikHub API">
        <b></b>
        <div>
         <b>TikHub API Marketplace</b> 提供 1,400+ 个 API 端点，覆盖 15+ 个社交平台，<br>包括 TikTok、Instagram、Threads、X、Reddit 等，每 1,000 次请求仅需 1 美元。
        </div>
    </a>
    <br>
    <a href="https://go.dteather.com/webshare?src=tiktokapi&placement=readme-cn" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/webshare.png" width="100" alt="Webshare Proxies">
        <b></b>
        <div>
         <b>高性价比、可靠的代理：</b> 用快速稳定的代理为你的爬虫加速。立即试用 10 个免费数据中心代理！
        </div>
    </a>
    <br>
    <a href="https://www.rapidproxy.io/?ref=tiktok" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/rapidproxy.png" width="100" alt="RapidProxy API">
        <b></b>
        <div>
         <b>RapidProxy</b> 使用快速、可靠的住宅代理，为你的爬虫与自动化赋能。<br>立即获取 9000 万+ 住宅 IP、500MB 免费流量、永不过期的带宽，每 GB 低至 $0.65。
        </div>
    </a>
</div>

## 目录

- [文档](#documentation)
- [快速开始](#getting-started)
  - [如何支持本项目](#how-to-support-the-project)
  - [安装](#installing)
  - [常见问题](#common-issues)
- [快速上手示例](#quick-start-guide)
  - [获取用户的最新视频和评论](#latest-videos)
  - [示例代码库](https://github.com/davidteather/TikTok-Api/tree/main/examples)

<a name="documentation"></a>
## 文档

完整文档见：[文档站点](https://davidteather.github.io/TikTok-Api)

**能正常使用吗？** [状态页面（英文）](https://davidteather.github.io/TikTok-Api/status.html)显示近期实测中每项功能的情况。

<a name="getting-started"></a>
## 快速开始

按照以下步骤开始使用本 API。

注意：如果你想系统学习网页爬虫，请查看我开源免费的课程：[Everything Web Scraping](https://go.dteather.com/everything-web-scraping?src=tiktokapi&placement=readme-cn)

<a name="how-to-support-the-project"></a>
### 如何支持本项目

- 给仓库点个 Star 😎
- 考虑在 GitHub 上[赞助](https://github.com/sponsors/davidteather)我
- 给我发邮件，或在 [LinkedIn](https://www.linkedin.com/in/davidteather/) 上告诉我你在用这个 API 做什么——我很乐意听到你的故事
- 为 issue 提交 PR :)

<a name="installing"></a>
### 安装

注意：需要 Python 3.10 及以上版本

如果遇到问题，请先查看仓库里的已关闭 issue；如果你发现久远的 issue 与现在的问题相同，也可以新开一个 issue。该代码库会受到 TikTok 更新的影响，有时需要一些时间来适配。

```sh
pip install TikTokApi
python -m playwright install
```

如果你更喜欢视频讲解，关于安装与设置可以看这段 [YouTube 视频](https://www.youtube.com/watch?v=-uCt1x8kINQ)（版本可能略旧，但安装步骤相同）。

如果你想快速了解如何在 Python 中监听 [TikTok Live](https://www.youtube.com/watch?v=307ijmA3_lc) 事件，也可以看这段短视频。

#### Docker 安装

将本仓库克隆到本地（或只拷贝 Dockerfile 和 `.dockerignore`，因为它会从 pip 安装 TikTokApi），然后运行以下命令：

```sh
docker build . -t tiktokapi:latest
docker run --rm -e ms_token tiktokapi:latest python3 your_script.py
```

`-e` 会传入终端中的一个环境变量，例如 `-e WEBSHARE_API_KEY`。如需传入多个变量（例如 `BRIGHTDATA_API_KEY` 和 `BRIGHTDATA_ZONE`），请使用 `--env-file .env`，文件中每行写一个 `NAME=value`。值两边不要加引号，因为 Docker 会把引号当作值的一部分。`.dockerignore` 会让 `.env` 文件不进入镜像，所以请确认它和 Dockerfile 在同一个文件夹里。

注意：以上示例假设你的脚本名为 your_script.py，且位于仓库根目录。

<a name="common-issues"></a>
### 常见问题

- 空响应异常（EmptyResponseException）——表示 TikTok 拦截了请求并检测到你是机器人。这可能来自你的环境设置或库本身。如果在获取列表的过程中出现，也可能表示 TikTok 连续返回了 5 个空页面
  - 请先查看[状态页面（英文）](https://davidteather.github.io/TikTok-Api/status.html)，看看你使用的功能在我们这边是否也失败
  - 你可能需要代理才能稳定抓取 TikTok。我做了一节[代理课程](https://go.dteather.com/everything-web-scraping-proxies?src=tiktokapi&placement=readme-cn)，讲解住宅代理与数据中心代理的区别等内容。我个人使用 [Webshare 的住宅代理](https://go.dteather.com/webshare?src=tiktokapi&placement=readme-cn)（联盟链接）效果不错，你也可以先试试他们的免费数据中心 IP 或其他更便宜的服务商
  - 不确定哪家代理服务商适合你？本库集成了我的 [ProxyProviders](https://go.dteather.com/proxyproviders?src=tiktokapi&placement=readme-cn) 包，只需一行 `create_sessions(proxy_provider=...)` 即可轻松试用并切换不同的代理服务商。用法参见 [examples/proxy_provider_example.py](https://github.com/davidteather/TikTok-Api/blob/main/examples/proxy_provider_example.py)

- “Browser has no attribute …”——请确认已执行 `python3 -m playwright install`。若问题仍在，请参考 [playwright-python](https://github.com/microsoft/playwright-python) 的快速上手指南

- “API 方法返回协程（Coroutine）”——库中很多方法是异步的，请确保在你的程序中使用 `await` 正确调用

<a name="quick-start-guide"></a>
## 快速上手示例

下面是一个示例，用于获取 TikTok 上最新的热门视频。更多示例见 [examples](https://github.com/davidteather/TikTok-Api/tree/main/examples) 目录。

注意：如果你想学习通过逆向工程进行网页抓取，请查看我开源免费的课程：[Web Scraping with Reverse Engineering](https://github.com/davidteather/web-scraping-with-reverse-engineering)

```py
from TikTokApi import TikTokApi
import asyncio
import os

ms_token = os.environ.get("ms_token", None) # 从 tiktok.com 的浏览器 Cookie 中获取你的 ms_token

async def trending_videos():
    async with TikTokApi() as api:
        await api.create_sessions(ms_tokens=[ms_token], num_sessions=1, sleep_after=3, browser=os.getenv("TIKTOK_BROWSER", "chromium"))
        async for video in api.trending.videos(count=30):
            print(video)
            print(video.as_dict)

if __name__ == "__main__":
    asyncio.run(trending_videos())
```

如需获取更多结果，请增大 `count`。例如，`api.user(username="therock").videos(count=100)` 会逐页请求，直到获取 100 个视频，或 TikTok 表示没有更多内容为止。

大多数人应保持 `cursor` 不变。它是 TikTok 自己用于获取下一页的值，不一定是偏移量，其格式因接口而异，并且可能会变化。

在仓库根目录下，使用 `-m` 方式可直接运行示例脚本：

```sh
python -m examples.trending_example
```

<a name="latest-videos"></a>
### 获取用户的最新视频和评论

下面的脚本会打印某个用户最新的 10 个视频及其播放量，然后打印最新视频的 20 条评论。[`ms_token`（英文）](https://davidteather.github.io/TikTok-Api/ms-token.html)是可选的。

```py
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
```

- **置顶视频：** TikTok 会把最多 3 个置顶视频排在最前面，即使是很久以前发布的。因此脚本请求 13 个视频，按日期排序后保留 10 个。
- **评论：** 按 TikTok 的顺序返回，不按日期排序，也不包含回复。如需回复，请使用 `comment.replies()`。
- **错误：** 脚本会打印 TikTok 返回的错误，并保留已获取的视频。`EmptyResponseException` 表示 TikTok 拒绝了请求，或中途停止返回数据。`InvalidResponseException` 通常表示该用户或视频不存在或未公开，但 TikTok 有时也会对确实存在的用户或视频返回它，因此请再试一次。请参阅[故障排除（英文）](https://davidteather.github.io/TikTok-Api/troubleshooting.html)。
- **统计数据：** `video.stats` 包含 `playCount`（播放量）、`diggCount`（点赞数）、`commentCount`（评论数）、`shareCount`（分享数）和 `collectCount`（收藏数）。这些值可能是字符串，请用 `int()` 转换。
- **其他数据：** `.as_dict` 包含 TikTok 返回的全部数据，例如用 `video.as_dict.get("desc")` 获取视频文案。完整的视频数据见[这个示例](https://gist.github.com/davidteather/7c30780bbc30772ba11ec9e0b909e99d)。TikTok 会不定期调整数据结构，请用 `.get()` 读取字段。
