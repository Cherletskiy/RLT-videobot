from app.application.diagnostics import DiagnosticsReport


def render_diagnostics_report(report: DiagnosticsReport) -> str:
    lines = [f"Status: {'ok' if report.overall_ok else 'error'}"]
    for probe in report.probes:
        lines.append(
            f"- {probe.name}: {'ok' if probe.ok else 'error'} ({probe.details})",
        )
    return "\n".join(lines)
