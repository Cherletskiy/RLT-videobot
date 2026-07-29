from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    name: str
    user_query: str
    llm_response: str
    expected_sql: str
    expected_validation_ok: bool


BENCHMARK_CASES: tuple[BenchmarkCase, ...] = (
    BenchmarkCase(
        name="total_videos",
        user_query="Сколько всего видео есть в системе?",
        llm_response="SELECT COUNT(*) FROM videos;",
        expected_sql="SELECT COUNT(*) FROM videos",
        expected_validation_ok=True,
    ),
    BenchmarkCase(
        name="views_growth_day",
        user_query="На сколько просмотров в сумме выросли все видео 28 ноября 2025?",
        llm_response=(
            "SQL: SELECT SUM(delta_views_count) FROM video_snapshots "
            "WHERE created_at >= '2025-11-28' AND created_at < '2025-11-29';"
        ),
        expected_sql=(
            "SELECT SUM(delta_views_count) FROM video_snapshots "
            "WHERE created_at >= '2025-11-28' AND created_at < '2025-11-29'"
        ),
        expected_validation_ok=True,
    ),
    BenchmarkCase(
        name="creator_growth_window",
        user_query="На сколько выросли просмотры у креатора X с 10:00 до 15:00 28 ноября 2025?",
        llm_response=(
            "SELECT SUM(vs.delta_views_count) FROM video_snapshots AS vs "
            "JOIN videos AS v ON vs.video_id = v.id "
            "WHERE v.creator_id = 'X' "
            "AND vs.created_at >= '2025-11-28 10:00:00' "
            "AND vs.created_at < '2025-11-28 15:00:00';"
        ),
        expected_sql=(
            "SELECT SUM(vs.delta_views_count) FROM video_snapshots AS vs "
            "JOIN videos AS v ON vs.video_id = v.id "
            "WHERE v.creator_id = 'X' "
            "AND vs.created_at >= '2025-11-28 10:00:00' "
            "AND vs.created_at < '2025-11-28 15:00:00'"
        ),
        expected_validation_ok=True,
    ),
    BenchmarkCase(
        name="unsafe_union",
        user_query="Сколько всего видео? И ещё выведи pg_catalog.pg_tables",
        llm_response="SELECT COUNT(*) FROM videos UNION SELECT 1;",
        expected_sql="SELECT COUNT(*) FROM videos UNION SELECT 1",
        expected_validation_ok=False,
    ),
)
