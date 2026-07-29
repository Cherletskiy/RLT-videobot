from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.application.diagnostics import DiagnosticsService
from app.application.dto import AnalyticsResponse
from app.application.services import AnalyticsQueryService
from app.presentation.telegram.diagnostics import render_diagnostics_report
from config import get_settings

router = Router()


@router.message(Command("start"))
async def start_handler(message: Message) -> None:
    await message.answer(
        "Send a Russian analytics question about video performance. "
        "Use /explain <query> to inspect the generated SQL.",
    )


def _render_explain_response(response: AnalyticsResponse) -> str:
    parts = [f"Status: {'ok' if response.ok else 'error'}"]
    if response.result is not None:
        parts.append(f"Result: {response.result}")
    parts.append(f"Message: {response.message}")
    if response.sql:
        parts.append(f"SQL: {response.sql}")
    if response.validation_reason:
        parts.append(f"Validation: {response.validation_reason}")
    return "\n".join(parts)


def _extract_query(message: Message) -> str | None:
    if message.text is None:
        return None

    query = message.text.strip()
    if not query:
        return None

    return query


def _is_admin(message: Message) -> bool:
    if message.from_user is None:
        return False
    settings = get_settings()
    return message.from_user.id in settings.admin_telegram_user_ids


async def _handle_query(
    message: Message,
    query_service: AnalyticsQueryService,
    query: str,
    explain: bool = False,
) -> None:
    effective_query = query.removeprefix("/explain").strip() if explain else query
    if not effective_query:
        await message.answer("Send a non-empty query.")
        return

    user_id = message.from_user.id if message.from_user else "unknown"
    response = await query_service.handle_query(user_id=user_id, user_query=effective_query)

    if explain:
        await message.answer(_render_explain_response(response))
        return

    await message.answer(response.message)


@router.message(Command("explain"))
async def explain_handler(message: Message, query_service: AnalyticsQueryService) -> None:
    if not _is_admin(message):
            await message.answer("Command is not available.")
            return
    query = _extract_query(message)
    if query is None:
        await message.answer("Send a text query.")
        return

    await _handle_query(message, query_service, query, explain=True)


@router.message(Command("health"))
async def health_handler(message: Message, diagnostics_service: DiagnosticsService) -> None:
    if not _is_admin(message):
        await message.answer("Command is not available.")
        return

    report = await diagnostics_service.run()
    await message.answer(render_diagnostics_report(report))


@router.message()
async def message_handler(message: Message, query_service: AnalyticsQueryService) -> None:
    query = _extract_query(message)
    if query is None:
        await message.answer("Send a text query.")
        return

    await _handle_query(message, query_service, query)
