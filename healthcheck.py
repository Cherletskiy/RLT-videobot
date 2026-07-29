import asyncio

from app.application.diagnostics import DiagnosticsService
from app.infrastructure.diagnostics import DatabaseProbe, OllamaProbe
from config import get_settings
from db.client import create_pool


async def main() -> int:
    settings = get_settings()
    pool = await create_pool()

    try:
        diagnostics_service = DiagnosticsService(
            probes=(
                DatabaseProbe(pool),
                OllamaProbe(settings.ollama_host),
            ),
        )
        report = await diagnostics_service.run()
    finally:
        await pool.close()

    for probe in report.probes:
        print(f"{probe.name}: {'ok' if probe.ok else 'error'} - {probe.details}")

    return 0 if report.overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
