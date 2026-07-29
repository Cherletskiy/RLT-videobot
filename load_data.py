import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from dateutil.parser import isoparse

from db.client import get_connection
from logging_config import setup_logger

logger = setup_logger(__name__)

DEFAULT_JSON_FILE = "videos.json"


def clean_keys(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(key).strip(): clean_keys(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [clean_keys(item) for item in obj]
    return obj


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load video data into PostgreSQL.")
    parser.add_argument(
        "json_file",
        nargs="?",
        default=DEFAULT_JSON_FILE,
        help=f"Path to the JSON file. Default: {DEFAULT_JSON_FILE}",
    )
    return parser.parse_args()


def read_payload(json_file: str) -> list[dict[str, Any]]:
    json_path = Path(json_file)
    if not json_path.exists():
        logger.error("file not found: %s", json_path)
        raise SystemExit(1)

    try:
        data = clean_keys(json.loads(json_path.read_text(encoding="utf-8")))
    except json.JSONDecodeError:
        logger.exception("invalid json: %s", json_path)
        raise SystemExit(1) from None

    videos = data.get("videos")
    if not isinstance(videos, list):
        logger.error("invalid payload: missing videos list")
        raise SystemExit(1)

    return videos


async def load_data(json_file: str) -> None:
    videos = read_payload(json_file)

    conn = await get_connection()
    try:
        already_loaded = await conn.fetchval("SELECT EXISTS (SELECT 1 FROM videos LIMIT 1)")
        if already_loaded:
            logger.info("data already present, import skipped")
            return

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

                for snapshot in video.get("snapshots", []):
                    await conn.execute(
                        """
                        INSERT INTO video_snapshots (
                            id, video_id, views_count, likes_count, comments_count, reports_count,
                            delta_views_count, delta_likes_count, delta_comments_count, delta_reports_count,
                            created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                        ON CONFLICT (id) DO NOTHING
                        """,
                        snapshot["id"],
                        snapshot["video_id"],
                        snapshot["views_count"],
                        snapshot["likes_count"],
                        snapshot["comments_count"],
                        snapshot["reports_count"],
                        snapshot["delta_views_count"],
                        snapshot["delta_likes_count"],
                        snapshot["delta_comments_count"],
                        snapshot["delta_reports_count"],
                        isoparse(snapshot["created_at"]),
                        isoparse(snapshot["updated_at"]),
                    )
    except Exception:
        logger.exception("data loading failed")
        raise SystemExit(1) from None
    finally:
        await conn.close()

    logger.info("data loaded: %s videos", len(videos))


if __name__ == "__main__":
    arguments = parse_arguments()
    asyncio.run(load_data(arguments.json_file))
