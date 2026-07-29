FROM python:3.12-slim

ENV UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml ./
RUN pip install --no-cache-dir uv
RUN uv sync --no-dev

COPY . .

CMD ["uv", "run", "python", "bot.py"]
