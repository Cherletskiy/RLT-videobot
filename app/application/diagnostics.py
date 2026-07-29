from dataclasses import dataclass

from app.application.interfaces import ServiceProbe


@dataclass(frozen=True, slots=True)
class ProbeStatus:
    name: str
    ok: bool
    details: str


@dataclass(frozen=True, slots=True)
class DiagnosticsReport:
    overall_ok: bool
    probes: tuple[ProbeStatus, ...]


class DiagnosticsService:
    def __init__(self, probes: tuple[ServiceProbe, ...]) -> None:
        self._probes = probes

    async def run(self) -> DiagnosticsReport:
        probe_statuses: list[ProbeStatus] = []
        for probe in self._probes:
            probe_statuses.append(await probe.check())

        return DiagnosticsReport(
            overall_ok=all(status.ok for status in probe_statuses),
            probes=tuple(probe_statuses),
        )
