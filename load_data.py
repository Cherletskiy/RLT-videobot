import asyncio
import json
import argparse
import sys
from pathlib import Path
from dateutil.parser import isoparse

from db.client import get_connection
from logging_config import setup_logger

logger = setup_logger(__name__)

DEFAULT_JSON_FILE = "videos.json"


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


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Load video data from JSON file into the database."
    )
    parser.add_argument(
        "json_file",
        nargs="?",
        default=DEFAULT_JSON_FILE,
        help=f"Path to the JSON file (default: {DEFAULT_JSON_FILE})",
    )
    return parser.parse_args()


async def load_data(json_file: str):
    json_path = Path(json_file)
    if not json_path.exists():
        logger.error(f"Error: File not found: {json_path}")
        sys.exit(1)

    logger.info(f"Loading data from {json_path}...")
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
            data = clean_keys(raw_data)
    except json.JSONDecodeError as e:
        logger.error(f"Error decoding JSON: {e}")
        sys.exit(1)

    if "videos" not in data:
        logger.error("Invalid JSON format: missing 'videos' key")
        sys.exit(1)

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
    except Exception as e:
        logger.error(f"An error occurred during data loading: {e}")
        sys.exit(1)
    finally:
        await conn.close()


if __name__ == "__main__":
    args = parse_arguments()
    asyncio.run(load_data(args.json_file))