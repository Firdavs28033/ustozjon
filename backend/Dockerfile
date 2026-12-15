# syntax=docker/dockerfile:1
# Development and CI image for the Django API. Production hardening happens in a later phase (OD-07).
FROM python:3.13-slim-bookworm AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    PATH="/opt/venv/bin:$PATH"

RUN pip install --no-cache-dir "uv>=0.9,<0.10"

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY . .
# Compile translations with Babel (pure Python, no system gettext needed).
RUN pybabel compile -d locale -D django
# Private media root (lesson images); a named volume in compose.yaml keeps it across restarts.
RUN mkdir -p /app/var/media && useradd --create-home --uid 10001 app && chown -R app /app
USER app

EXPOSE 8000
CMD ["/app/docker/entrypoint.sh"]
