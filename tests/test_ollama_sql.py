from bot import is_safe_sql
from ollama_local.client import _generate_sql_sync


def test_generate_sql_strips_code_fence_and_suffix() -> None:
    def fake_generate(**_: object) -> dict[str, str]:
        return {"response": "```sql\nSELECT COUNT(*) FROM videos;\n```"}

    sql = _generate_sql_sync("Сколько всего видео?", generate=fake_generate)

    assert sql == "SELECT COUNT(*) FROM videos"


def test_generate_sql_keeps_select_only() -> None:
    def fake_generate(**_: object) -> dict[str, str]:
        return {"response": "SQL: SELECT SUM(delta_views_count) FROM video_snapshots;"}

    sql = _generate_sql_sync(
        ("На сколько просмотров в сумме выросли все видео 28 ноября 2025?"),
        generate=fake_generate,
    )

    assert sql == "SELECT SUM(delta_views_count) FROM video_snapshots"


def test_is_safe_sql_accepts_expected_tables() -> None:
    assert is_safe_sql("SELECT COUNT(*) FROM videos")
    assert is_safe_sql(
        "SELECT SUM(vs.delta_views_count) FROM video_snapshots AS vs "
        "JOIN videos AS v ON vs.video_id = v.id",
    )


def test_is_safe_sql_rejects_dml() -> None:
    assert not is_safe_sql("DELETE FROM videos")
