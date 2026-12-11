FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY cascade cascade
COPY integrations integrations
RUN uv sync --locked --no-dev
ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["cascade", "serve", "--host", "0.0.0.0", "--port", "8000"]
