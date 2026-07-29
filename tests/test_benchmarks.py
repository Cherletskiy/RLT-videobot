from benchmarks.cases import BENCHMARK_CASES
from benchmarks.runner import build_summary, run_benchmark_suite


def test_benchmark_suite_passes_all_cases() -> None:
    results = run_benchmark_suite()

    assert len(results) == len(BENCHMARK_CASES)
    assert all(result.passed for result in results)


def test_benchmark_summary_contains_totals() -> None:
    summary = build_summary(run_benchmark_suite())

    assert "Passed" in summary
    assert "benchmark cases" in summary
