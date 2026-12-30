FROM python:3.12-slim-bookworm

WORKDIR /app
RUN apt-get update && apt-get install -y libatomic1
RUN pip install --no-cache-dir TikTokApi && python -m playwright install --with-deps chromium
COPY . .
