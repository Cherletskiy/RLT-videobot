from app.application.services import AnalyticsQueryService
from app.infrastructure.sql_generator import OllamaSqlGenerator, normalize_sql
from app.infrastructure.sql_validator import ReadOnlySqlValidator


class StubValidator:
    def __init__(self, is_valid: bool) -> None:
        self._is_valid = is_valid

    def validate(self, sql: str) -> bool:
        return self._is_valid


class StubExecutor:
    def __init__(self, result: int | None) -> None:
        self._result = result

    async def execute(self, sql: str) -> int | None:
        return self._result


class StubGenerator:
    def __init__(self, sql: str) -> None:
        self._sql = sql

    async def generate(self, user_query: str) -> str:
        return self._sql


def test_normalize_sql_strips_code_fence_and_suffix() -> None:
    sql = normalize_sql("```sql\nSELECT COUNT(*) FROM videos;\n```")

    assert sql == "SELECT COUNT(*) FROM videos"


def test_ollama_sql_generator_keeps_select_only() -> None:
    def fake_generate(**_: object) -> dict[str, str]:
        return {"response": "SQL: SELECT SUM(delta_views_count) FROM video_snapshots;"}

    generator = OllamaSqlGenerator(host="http://localhost:11434", model="llama3.1:8b")
    sql = generator._generate_sync(
        "На сколько просмотров в сумме выросли все видео 28 ноября 2025?",
        generate=fake_generate,
    )

    assert sql == "SELECT SUM(delta_views_count) FROM video_snapshots"


def test_sql_validator_accepts_expected_tables() -> None:
    validator = ReadOnlySqlValidator()

    assert validator.validate("SELECT COUNT(*) FROM videos")
    assert validator.validate(
        "SELECT SUM(vs.delta_views_count) FROM video_snapshots AS vs "
        "JOIN videos AS v ON vs.video_id = v.id",
    )


def test_sql_validator_rejects_dml() -> None:
    validator = ReadOnlySqlValidator()

    assert not validator.validate("DELETE FROM videos")


async def test_query_service_returns_result_message() -> None:
    service = AnalyticsQueryService(
        sql_generator=StubGenerator("SELECT COUNT(*) FROM videos"),
        sql_validator=StubValidator(True),
        query_executor=StubExecutor(42),
    )

    response = await service.handle_query(user_id=1, user_query="Сколько всего видео?")

    assert response.ok is True
    assert response.result == 42
    assert response.message == "42"


async def test_query_service_rejects_invalid_sql() -> None:
    service = AnalyticsQueryService(
        sql_generator=StubGenerator("SELECT COUNT(*) FROM videos"),
        sql_validator=StubValidator(False),
        query_executor=StubExecutor(42),
    )

    response = await service.handle_query(user_id=1, user_query="Сколько всего видео?")

    assert response.ok is False
    assert response.message == "The generated query did not pass validation."
