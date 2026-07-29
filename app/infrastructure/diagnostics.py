import asyncio

import asyncpg
import ollama

from app.application.diagnostics import ProbeStatus


class DatabaseProbe:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def check(self) -> ProbeStatus:
        try:
            async with self._pool.acquire() as conn:
                value = await conn.fetchval("SELECT 1")
        except Exception as exc:
            return ProbeStatus(name="database", ok=False, details=str(exc))

        if value != 1:
            return ProbeStatus(name="database", ok=False, details="unexpected probe result")

        return ProbeStatus(name="database", ok=True, details="ok")


class OllamaProbe:
    def __init__(self, host: str) -> None:
        self._client = ollama.Client(host=host)

    def _check_sync(self) -> ProbeStatus:
        try:
            response = self._client.list()
        except Exception as exc:
            return ProbeStatus(name="ollama", ok=False, details=str(exc))

        models = response.get("models", [])
        return ProbeStatus(name="ollama", ok=True, details=f"ok ({len(models)} models visible)")

    async def check(self) -> ProbeStatus:
        return await asyncio.to_thread(self._check_sync)
