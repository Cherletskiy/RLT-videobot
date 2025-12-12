import asyncio
import json

from dateutil.parser import isoparse

from db.client import get_connection
from logging_config import setup_logger

logger = setup_logger(__name__)

JSON_FILE = "videos.json"


def clean_keys(obj):
    """
    Рекурсивно удаляет начальные и конечные пробелы из ключей словарей,
    которые могут присутствовать в JSON из-за ошибок форматирования.
    """
    if isinstance(obj, dict):
        return {key.strip(): clean_keys(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [clean_keys(item) for item in obj]
    else:
        return obj


async def load_data():
    logger.info("Loading data from JSON...")
    with open(JSON_FILE, "r", encoding="utf-8") as f:
        raw_data = json.load(f)
        data = clean_keys(raw_data)

    videos = data["videos"]
    logger.info(f"Found {len(videos)} videos")

    conn = await get_connection()
    try:
        async with conn.transaction():
            for video in videos:
                await conn.execute(
                    """
                    INSERT INTO videos (
                        id, creator_id, video_created_at, views_count, likes_count,
                        comments_count, reports_count, created_at, updated_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                    ON CONFLICT (id) DO NOTHING
                """,
                    video["id"],
                    video["creator_id"],
                    isoparse(video["video_created_at"]),
                    video["views_count"],
                    video["likes_count"],
                    video["comments_count"],
                    video["reports_count"],
                    isoparse(video["created_at"]),
                    isoparse(video["updated_at"]),
                )

                # Загрузка снапшотов
                for snap in video.get("snapshots", []):
                    await conn.execute(
                        """
                        INSERT INTO video_snapshots (
                            id, video_id, views_count, likes_count, comments_count, reports_count,
                            delta_views_count, delta_likes_count, delta_comments_count, delta_reports_count,
                            created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                        ON CONFLICT (id) DO NOTHING
                    """,
                        snap["id"],
                        snap["video_id"],
                        snap["views_count"],
                        snap["likes_count"],
                        snap["comments_count"],
                        snap["reports_count"],
                        snap["delta_views_count"],
                        snap["delta_likes_count"],
                        snap["delta_comments_count"],
                        snap["delta_reports_count"],
                        isoparse(snap["created_at"]),
                        isoparse(snap["updated_at"]),
                    )
        logger.info("Data loaded successfully")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(load_data())
