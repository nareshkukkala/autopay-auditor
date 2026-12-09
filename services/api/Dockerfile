FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_HTTP_TIMEOUT=180 UV_CONCURRENT_DOWNLOADS=2
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY autopay ./autopay
# consent records must live on a mounted persistent volume (see README)
ENV CONSENT_LOG_PATH=/data/consent.jsonl
VOLUME /data
EXPOSE 8000
CMD ["uv", "run", "--no-dev", "uvicorn", "autopay.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
