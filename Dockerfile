FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
ENV VITE_FITADAPT_API_URL=/
RUN npm run build

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /uvx /bin/
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1
COPY pyproject.toml uv.lock README.md ./
COPY src/ src/
RUN uv sync --frozen --no-dev
COPY --from=frontend /build/dist /app/web/dist
COPY deploy/ deploy/
RUN useradd --create-home appuser
USER appuser
ENV PORT=8000
EXPOSE 8000
CMD ["sh","-c","exec .venv/bin/uvicorn deploy.app:app --host 0.0.0.0 --port ${PORT} --limit-concurrency 8 --timeout-keep-alive 5 --no-access-log"]
