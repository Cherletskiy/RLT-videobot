from app.application.diagnostics import DiagnosticsReport, DiagnosticsService, ProbeStatus
from app.presentation.telegram.diagnostics import render_diagnostics_report


class StubProbe:
    def __init__(self, name: str, ok: bool, details: str) -> None:
        self._status = ProbeStatus(name=name, ok=ok, details=details)

    async def check(self) -> ProbeStatus:
        return self._status


async def test_diagnostics_service_reports_overall_ok() -> None:
    service = DiagnosticsService(
        probes=(
            StubProbe("database", True, "ok"),
            StubProbe("ollama", True, "ok"),
        ),
    )

    report = await service.run()

    assert report.overall_ok is True
    assert len(report.probes) == 2


async def test_diagnostics_service_reports_failure() -> None:
    service = DiagnosticsService(
        probes=(
            StubProbe("database", True, "ok"),
            StubProbe("ollama", False, "connection refused"),
        ),
    )

    report = await service.run()

    assert report.overall_ok is False
    assert report.probes[1].details == "connection refused"


def test_render_diagnostics_report() -> None:
    report = DiagnosticsReport(
        overall_ok=False,
        probes=(
            ProbeStatus(name="database", ok=True, details="ok"),
            ProbeStatus(name="ollama", ok=False, details="timeout"),
        ),
    )

    rendered = render_diagnostics_report(report)

    assert "Status: error" in rendered
    assert "- database: ok (ok)" in rendered
    assert "- ollama: error (timeout)" in rendered
