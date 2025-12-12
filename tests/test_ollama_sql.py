import pytest

from ollama_local.client import generate_sql


@pytest.mark.asyncio
async def test_total_videos_count():
    query = "Сколько всего видео есть в системе?"
    sql = await generate_sql(query)
    print("\nSQL (всего видео):", sql)

    assert sql.strip().endswith("SELECT COUNT(*) FROM videos;")


@pytest.mark.asyncio
async def test_video_with_100k_views():
    query = "Сколько видео набрало больше 100000 просмотров за всё время?"
    sql = await generate_sql(query)
    print("\nSQL (>100k просмотров):", sql)

    normalized = sql.lower().replace(" ", "")
    assert "selectcount(*)" in normalized
    assert "fromvideos" in normalized
    assert "views_count>100000" in normalized or "views_count > 100000" in sql.lower()
    assert sql.strip().endswith(";")


@pytest.mark.asyncio
async def test_growth_on_date():
    query = "На сколько просмотров в сумме выросли все видео 28 ноября 2025?"
    sql = await generate_sql(query)
    print("\nSQL (прирост 28 ноября):", sql)

    # Принимаем оба варианта фильтрации по дню
    assert "sum(delta_views_count)" in sql.lower()
    assert "video_snapshots" in sql.lower()
    assert "2025-11-28" in sql

    # Проверяем либо ::date, либо диапазон
    assert ("created_at::date = '2025-11-28'" in sql) or (
        "created_at >= '2025-11-28' AND created_at < '2025-11-29'" in sql
    )

    assert sql.strip().endswith(";")
