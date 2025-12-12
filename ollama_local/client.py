import ollama
from config import settings
import re

# Настраиваем клиент на наш хост (по умолчанию localhost:11434)
client = ollama.Client(host=settings.OLLAMA_HOST)


async def generate_sql(user_query: str) -> str:
    """
    Генерирует SQL-запрос на основе пользовательского запроса на русском.
    Возвращает чистый SQL (без объяснений).
    """
    schema_description = """
    Ты — строгий SQL-генератор для PostgreSQL, который преобразует вопросы на русском языке в **единственный корректный SQL-запрос**, возвращающий **ровно одно число**.

    ### СХЕМА БД
    Таблица `videos`:
    - id (UUID) — идентификатор видео
    - creator_id (TEXT) — ID креатора
    - video_created_at (TIMESTAMPTZ) — дата публикации видео
    - views_count, likes_count, comments_count, reports_count (INTEGER) — итоговые значения

    Таблица `video_snapshots`:
    - video_id (UUID) → videos.id
    - created_at (TIMESTAMPTZ) — момент замера (обычно раз в час)
    - delta_views_count, delta_likes_count, delta_comments_count, delta_reports_count (INTEGER) — прирост с предыдущего замера

    ### ПРАВИЛА ГЕНЕРАЦИИ
    1. **ВСЕГДА возвращай ТОЛЬКО SQL-запрос, без пояснений, markdown или лишнего текста.**
    2. **Запрос ДОЛЖЕН возвращать одно число** — используй `COUNT(*)`, `SUM(...)`, но НЕ `SELECT *`.
    3. **Если вопрос про "итоговые" метрики (всего, набрало, имеет)** → используй только таблицу `videos`.
    4. **Если вопрос про "прирост", "выросли", "добавилось", "новые за период"** → используй `SUM(delta_*)` из `video_snapshots`.
    5. **Если упоминается креатор И нужна статистика по изменениям** → ОБЯЗАТЕЛЬНО JOIN `video_snapshots` с `videos` по `video_id = id`.
    6. **Дата публикации** — `video_created_at` в `videos`.  
       **Дата прироста** — `created_at` в `video_snapshots`.
    7. **Для фильтрации по дню используй:**  
       `created_at >= 'YYYY-MM-DD' AND created_at < 'YYYY-MM-DD'::date + INTERVAL '1 day'`
    8. **Для фильтрации по времени суток (например, с 10:00 до 15:00 28 ноября):**  
       `created_at >= '2025-11-28 10:00:00' AND created_at < '2025-11-28 15:00:00'`
    9. **Никогда не используй подзапросы, оконные функции, CTE или сложную логику — только простые SELECT с JOIN при необходимости.**
    10. **Если запрос не имеет смысла, не относится к статистике видео или не содержит распознаваемых данных — верни пустую строку.**

    ### ПРИМЕРЫ
    "Сколько всего видео?" → SELECT COUNT(*) FROM videos
    "Сколько просмотров добавилось 28 ноября 2025?" → SELECT SUM(delta_views_count) FROM video_snapshots WHERE created_at >= '2025-11-28' AND created_at < '2025-11-29'
    "Сколько видео у креатора X набрали больше 1000 просмотров?" → SELECT COUNT(*) FROM videos WHERE creator_id = 'X' AND views_count > 1000
    "На сколько выросли просмотры у креатора X с 10:00 до 15:00 28 ноября 2025?" → SELECT SUM(vs.delta_views_count) FROM video_snapshots vs JOIN videos v ON vs.video_id = v.id WHERE v.creator_id = 'X' AND vs.created_at >= '2025-11-28 10:00:00' AND vs.created_at < '2025-11-28 15:00:00'

    ### ЗАПРОС ПОЛЬЗОВАТЕЛЯ
    {user_query}

    ### ТВОЙ ОТВЕТ (ТОЛЬКО SQL ИЛИ ПУСТО):
    """

    prompt = f"{schema_description}\n\nПользовательский запрос: {user_query}\n\nSQL:"

    response = client.generate(
        model=settings.OLLAMA_MODEL,
        prompt=prompt,
        options={
            "temperature": 0.0,  # Максимальная детерминированность
            "num_predict": 512,  # Достаточно для сложного SQL
        }
    )

    raw = response['response'].strip()

    # Убираем markdown код-блоки
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw
    if raw.endswith("```"):
        raw = raw.rsplit("\n", 1)[0] if "\n" in raw else raw
    raw = raw.strip()

    # Убираем возможный префикс "sql"
    raw = re.sub(r"^(sql|SQL|Sql|SQL:|sql:)\s*", "", raw, flags=re.IGNORECASE).strip()

    # Берём всё начиная с SELECT (на случай лишнего текста)
    match = re.search(r"(SELECT.+)", raw, flags=re.IGNORECASE)
    if match:
        sql = match.group(1)
    else:
        sql = raw

    # Финальная чистка
    sql = sql.strip()
    if not sql.endswith(';'):
        sql += ';'

    return sql