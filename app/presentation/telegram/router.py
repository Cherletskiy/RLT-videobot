from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.application.services import AnalyticsQueryService

router = Router()


@router.message(Command("start"))
async def start_handler(message: Message) -> None:
    await message.answer(
        "Send a Russian analytics question about video performance. The bot returns one number.",
    )


@router.message()
async def message_handler(message: Message, query_service: AnalyticsQueryService) -> None:
    if message.text is None:
        await message.answer("Send a text query.")
        return

    query = message.text.strip()
    if not query:
        await message.answer("Send a non-empty query.")
        return

    user_id = message.from_user.id if message.from_user else "unknown"
    response = await query_service.handle_query(user_id=user_id, user_query=query)
    await message.answer(response.message)
