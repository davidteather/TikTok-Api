---
myst:
  html_meta:
    description: Install TikTokApi and the browser it needs, with pip or Docker.
---

# Install

You need Python 3.10 or later.

```sh
pip install TikTokApi
python -m playwright install chromium
```

The second command downloads the browser that TikTokApi drives. Leave off `chromium` to get Firefox and WebKit too.

On a Linux server, use `python -m playwright install --with-deps chromium` to get the system packages too.

Next, follow the [quick start](quickstart.md).

## Upgrade

TikTok changes often, so update before you report a problem. These docs describe {sub-ref}`release`. `pip show TikTokApi` prints the version you have, and the [releases page](https://github.com/davidteather/TikTok-Api/releases) lists what changed.

```sh
pip install --upgrade TikTokApi
python -m playwright install chromium
```

## Docker

Save this as `Dockerfile` next to your script:

```dockerfile
FROM python:3.12-slim-bookworm

WORKDIR /app
RUN apt-get update && apt-get install -y libatomic1
RUN pip install --no-cache-dir TikTokApi && python -m playwright install --with-deps chromium
COPY . .
```

`COPY . .` puts every file in the folder into the image, and anyone who gets the image can read them. To leave out `.env` files, save this next to it as `.dockerignore` (not `.dockerignore.txt`). Keys in any other file are still copied:

```{literalinclude} ../.dockerignore
:language: text
```

If you cloned the repository, check that you have both files. Older copies have no `.dockerignore`. Then run:

```sh
docker build . -t tiktokapi:latest
docker run --rm -e ms_token tiktokapi:latest python3 your_script.py
```

`-e ms_token` passes your [`ms_token`](ms-token.md) into the container if you have set one. It is optional.

Pass [proxy](proxies.md) keys the same way, such as `-e WEBSHARE_API_KEY`. To pass several at once, list them in a file named `.env`:

```text
BRIGHTDATA_API_KEY=your-key
BRIGHTDATA_ZONE=your-zone
```

```sh
docker run --rm --env-file .env tiktokapi:latest python3 your_script.py
```

Don't put quotes around a value, because Docker keeps them as part of it.

## Video walkthrough

[This video](https://www.youtube.com/watch?v=-uCt1x8kINQ) shows the setup. It uses an older version, but the install steps are the same.
