import asyncio
import re
from collections.abc import Callable
from typing import Any

import ollama

from config import get_settings

PROMPT_TEMPLATE = """
You convert a Russian natural-language analytics question into one PostgreSQL query.

Rules:
- Return SQL only.
- The query must return exactly one numeric value.
- Use `videos` for final metrics.
- Use `video_snapshots` for growth metrics.
- Join `video_snapshots` to `videos` by `video_id = id` when the query filters by creator and asks about growth.
- `video_created_at` is the publication timestamp.
- `created_at` in `video_snapshots` is the snapshot timestamp.
- For day filters use a half-open range.
- Do not use DML, DDL, CTE, window functions, or multiple statements.
- Return an empty string if the request is not a valid video analytics question.

Schema:
videos(id UUID, creator_id TEXT, video_created_at TIMESTAMPTZ, views_count INTEGER, likes_count INTEGER, comments_count INTEGER, reports_count INTEGER, created_at TIMESTAMPTZ, updated_at TIMESTAMPTZ)
video_snapshots(id TEXT, video_id UUID, views_count INTEGER, likes_count INTEGER, comments_count INTEGER, reports_count INTEGER, delta_views_count INTEGER, delta_likes_count INTEGER, delta_comments_count INTEGER, delta_reports_count INTEGER, created_at TIMESTAMPTZ, updated_at TIMESTAMPTZ)

Examples:
"Сколько всего видео?" -> SELECT COUNT(*) FROM videos
"Сколько просмотров добавилось 28 ноября 2025?" -> SELECT SUM(delta_views_count) FROM video_snapshots WHERE created_at >= '2025-11-28' AND created_at < '2025-11-29'
"Сколько видео у креатора X набрали больше 1000 просмотров?" -> SELECT COUNT(*) FROM videos WHERE creator_id = 'X' AND views_count > 1000
"На сколько выросли просмотры у креатора X с 10:00 до 15:00 28 ноября 2025?" -> SELECT SUM(vs.delta_views_count) FROM video_snapshots AS vs JOIN videos AS v ON vs.video_id = v.id WHERE v.creator_id = 'X' AND vs.created_at >= '2025-11-28 10:00:00' AND vs.created_at < '2025-11-28 15:00:00'

Question:
{user_query}

SQL:
""".strip()


def normalize_sql(raw: str) -> str:
    value = raw.strip()

    if value.startswith("```"):
        value = value.split("\n", 1)[1] if "\n" in value else value
    if value.endswith("```"):
        value = value.rsplit("\n", 1)[0] if "\n" in value else value

    value = re.sub(r"^(sql:?)[\s]*", "", value, flags=re.IGNORECASE).strip()
    match = re.search(r"(SELECT.+)", value, flags=re.IGNORECASE | re.DOTALL)
    if match:
        value = match.group(1)

    return value.rstrip(";").strip()


class OllamaSqlGenerator:
    def __init__(self, host: str, model: str) -> None:
        self._host = host
        self._model = model

    def _build_client(self) -> ollama.Client:
        return ollama.Client(host=self._host)

    def _generate_sync(
        self,
        user_query: str,
        generate: Callable[..., dict[str, Any]] | None = None,
    ) -> str:
        generator = generate or self._build_client().generate
        response = generator(
            model=self._model,
            prompt=PROMPT_TEMPLATE.format(user_query=user_query),
            options={"temperature": 0.0, "num_predict": 512},
        )
        return normalize_sql(str(response.get("response", "")))

    async def generate(self, user_query: str) -> str:
        return await asyncio.to_thread(self._generate_sync, user_query)


def build_sql_generator() -> OllamaSqlGenerator:
    settings = get_settings()
    return OllamaSqlGenerator(
        host=settings.ollama_host,
        model=settings.ollama_model,
    )
