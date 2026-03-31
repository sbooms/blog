FROM mcr.microsoft.com/playwright/python:v1.58.0-noble

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml ./
RUN uv sync --no-dev

COPY . .

RUN mkdir -p /app/logs

ENV PYTHONPATH=/app

EXPOSE 8001

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
