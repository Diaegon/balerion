FROM python:3.12-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

# Install dependencies first (layer cache: only invalidated when pyproject.toml changes)
COPY pyproject.toml uv.lock* ./
ARG INSTALL_DEV=false
RUN if [ "$INSTALL_DEV" = "true" ]; then \
        uv sync --frozen; \
    else \
        uv sync --frozen --no-dev; \
    fi

# Copy source
COPY balerion/ ./balerion/

# Non-root user
RUN useradd -m -u 1000 balerion && chown -R balerion /app
USER balerion

# Ensure data dir exists
RUN mkdir -p /app/data/attachments

CMD ["uv", "run", "python", "-m", "balerion.main"]
