# RLT Video Analytics Bot

Telegram bot for Russian natural-language video analytics queries. The bot converts a question into PostgreSQL SQL, validates the generated query, executes it, and returns one numeric result.

## Stack

- Python 3.12
- Aiogram 3
- PostgreSQL 15
- Ollama
- Pydantic Settings
- uv
- Ruff
- Mypy
- Pytest

## Requirements

- Docker and Docker Compose
- Python 3.12+
- uv
- Telegram bot token

## Local setup

```bash
cp .env.example .env
uv sync
```

Apply migrations:

```bash
uv run python -m migrations.migrate
```

The migration step also provisions the read-only runtime role used by the bot.

Load data:

```bash
uv run python load_data.py videos.json
```

Run the bot:

```bash
uv run python bot.py
```

## Docker

```bash
docker compose up -d --build
```

`DB_USER` and `DB_PASSWORD` are admin credentials for migrations and data loading.
`APP_DB_USER` and `APP_DB_PASSWORD` are the read-only runtime credentials used by the bot.
`ADMIN_TELEGRAM_USER_IDS` is a comma-separated allowlist for admin-only bot commands.
`BOOTSTRAP_DATA_FILE` points to the dataset used by the bootstrap service.
`TELEGRAM_PROXY_URL` is optional and can be used in restricted networks where direct access to Telegram is unavailable.

The Docker flow is automatic:

- waits for PostgreSQL
- applies migrations
- provisions the runtime read-only role
- loads the dataset when the database is empty
- starts the bot after bootstrap completes

## Quality

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run pytest
uv run pre-commit run --all-files
```

Run the benchmark suite:

```bash
uv run python -m benchmarks.runner
```

Run diagnostics:

```bash
uv run python healthcheck.py
```

## Project layout

- `bot.py` application entrypoint
- `app/presentation/telegram` Telegram adapter
- `app/application` use-case orchestration
- `app/infrastructure/sql_generator.py` Ollama SQL generation
- `app/infrastructure/sql_validator.py` SQL guardrails and validation
- `app/infrastructure/query_repository.py` PostgreSQL query execution
- `config.py` application settings
- `db/client.py` PostgreSQL access
- `migrations/` SQL migrations
- `load_data.py` JSON import
- `tests/` unit tests

## Bot usage

- Plain message: returns one numeric result
- `/explain <query>`: returns status, generated SQL, validation details, and result when available
- `/health`: admin-only runtime diagnostics for the database and Ollama

## Telegram connectivity

- If direct access to Telegram works, leave `TELEGRAM_PROXY_URL` empty
- If the host or container cannot reach Telegram directly, set `TELEGRAM_PROXY_URL=http://host:port`
- Proxy support is optional and does not affect environments with direct Telegram access

## Security model

- SQL is validated before execution
- the bot uses a read-only PostgreSQL role at runtime
- migrations and data import use admin credentials

## Audit trail

- every request is persisted to `query_audit_log`
- stored fields include user query, generated SQL, validation outcome, result, error message, and latency

## Benchmarking

- benchmark cases live in `benchmarks/cases.py`
- the local runner validates SQL normalization and validation outcomes
- use `uv run python -m benchmarks.runner` to print a benchmark summary

## Diagnostics

- `healthcheck.py` runs runtime diagnostics from the command line
- Docker uses the same healthcheck command for the bot container
- the bot exposes `/health` for admin-only runtime checks
