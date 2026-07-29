from collections.abc import Callable
from dataclasses import dataclass

from app.infrastructure.sql_generator import OllamaSqlGenerator
from app.infrastructure.sql_validator import ReadOnlySqlValidator
from benchmarks.cases import BENCHMARK_CASES, BenchmarkCase


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    name: str
    generated_sql: str
    sql_match: bool
    validation_match: bool
    validation_ok: bool

    @property
    def passed(self) -> bool:
        return self.sql_match and self.validation_match


def _fake_generate_factory(response: str) -> Callable[..., dict[str, str]]:
    def fake_generate(**_: object) -> dict[str, str]:
        return {"response": response}

    return fake_generate


def run_case(case: BenchmarkCase) -> BenchmarkResult:
    generator = OllamaSqlGenerator(host="http://localhost:11434", model="llama3.1:8b")
    validator = ReadOnlySqlValidator()

    generated_sql = generator._generate_sync(
        case.user_query,
        generate=_fake_generate_factory(case.llm_response),
    )
    validation = validator.validate(generated_sql)

    return BenchmarkResult(
        name=case.name,
        generated_sql=generated_sql,
        sql_match=generated_sql == case.expected_sql,
        validation_match=validation.ok == case.expected_validation_ok,
        validation_ok=validation.ok,
    )


def run_benchmark_suite() -> list[BenchmarkResult]:
    return [run_case(case) for case in BENCHMARK_CASES]


def build_summary(results: list[BenchmarkResult]) -> str:
    passed = sum(result.passed for result in results)
    total = len(results)
    lines = [f"Passed {passed}/{total} benchmark cases"]
    for result in results:
        status = "PASS" if result.passed else "FAIL"
        lines.append(
            f"- {status} {result.name}: sql_match={result.sql_match}, "
            f"validation_ok={result.validation_ok}",
        )
    return "\n".join(lines)


if __name__ == "__main__":
    print(build_summary(run_benchmark_suite()))
