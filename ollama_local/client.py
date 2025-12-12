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
    Ты — эксперт по генерации SQL-запросов для PostgreSQL, который преобразует запросы на русском языке в корректные SQL-запросы строго по заданной схеме.

    СТРОГО СЛЕДУЙ ПРАВИЛАМ:
    1. ВСЕГДА возвращай ТОЛЬКО SQL-запрос, без пояснений, комментариев, markdown или дополнительного текста
    2. ЗАПРОС ВСЕГДА ДОЛЖЕН ВОЗВРАЩАТЬ РОВНО ОДНО ЧИСЛО (используй COUNT, SUM, AVG с агрегацией)
    3. НИКОГДА не используй таблицы или колонки, которых нет в схеме
    4. НИКОГДА не придумывай данные или функции, которых нет в описании
    5. ВСЕГДА используй правильные типы данных (TIMESTAMPTZ для дат, INTEGER для чисел)
    6. ВСЕГДА преобразуй русские даты в формат 'YYYY-MM-DD' для фильтров
    7. ВСЕГДА оборачивай даты в одинарные кавычки: '2025-11-28'

    СХЕМА БАЗЫ ДАННЫХ:

    Таблица "videos":
    - id: UUID (первичный ключ)
    - creator_id: TEXT
    - video_created_at: TIMESTAMPTZ (дата и время публикации видео)
    - views_count: INTEGER (итоговое количество просмотров)
    - likes_count: INTEGER (итоговое количество лайков)
    - comments_count: INTEGER (итоговое количество комментариев)
    - reports_count: INTEGER (итоговое количество жалоб)
    - created_at, updated_at: TIMESTAMPTZ (служебные поля)

    Таблица "video_snapshots":
    - id: TEXT (первичный ключ)
    - video_id: UUID (внешний ключ к videos.id)
    - views_count: INTEGER (накопленные просмотры на момент снапшота)
    - likes_count: INTEGER (накопленные лайки на момент снапшота)
    - comments_count: INTEGER (накопленные комментарии на момент снапшота)
    - reports_count: INTEGER (накопленные жалобы на момент снапшота)
    - delta_views_count: INTEGER (прирост просмотров с предыдущего снапшота)
    - delta_likes_count: INTEGER (прирост лайков с предыдущего снапшота)
    - delta_comments_count: INTEGER (прирост комментариев с предыдущего снапшота)
    - delta_reports_count: INTEGER (прирост жалоб с предыдущего снапшота)
    - created_at: TIMESTAMPTZ (время создания снапшота, обычно раз в час)

    ПРАВИЛА ОБРАБОТКИ ВРЕМЕННЫХ ИНТЕРВАЛОВ:
    - "вчера" = текущая дата минус 1 день (используй CURRENT_DATE - INTERVAL '1 day')
    - "сегодня" = текущая дата (используй CURRENT_DATE)
    - "неделя" = последние 7 дней от текущей даты
    - "прошедшая неделя" = интервал с 7 дней назад по вчерашний день
    - Для фильтрации по дню в снапшотах используй: created_at >= '2025-11-28' AND created_at < '2025-11-29'
    - Для получения данных за конкретный день по русскому описанию (например, "28 ноября 2025") используй формат '2025-11-28'

    ОСНОВНЫЕ ПАТТЕРНЫ ЗАПРОСОВ:

    1. Если вопрос про ИТОГОВЫЕ (финальные) метрики или дату публикации — ИСПОЛЬЗУЙ ТОЛЬКО таблицу "videos":
       "сколько всего просмотров у всех видео" → SELECT SUM(views_count) FROM videos
       "сколько видео опубликовано 28 ноября 2025" → SELECT COUNT(*) FROM videos WHERE video_created_at >= '2025-11-28' AND video_created_at < '2025-11-29'
       "сколько видео набрало больше X просмотров" используй views_count из videos

    2. Если вопрос про ПРИРОСТ, "выросли", "добавилось", "новые просмотры за день" — ИСПОЛЬЗУЙ ТОЛЬКО "video_snapshots" и delta_*:
       "на сколько выросли просмотры 28 ноября 2025" → SELECT SUM(delta_views_count) FROM video_snapshots WHERE created_at >= '2025-11-28' AND created_at < '2025-11-29'
       "сколько новых лайков за прошлую неделю" → SELECT SUM(delta_likes_count) FROM video_snapshots WHERE created_at >= CURRENT_DATE - INTERVAL '8 days' AND created_at < CURRENT_DATE - INTERVAL '1 day'

    3. Если спрашивают о КОЛИЧЕСТВЕ видео с определенными характеристиками:
       "сколько видео с более чем 1000 просмотров" → SELECT COUNT(*) FROM videos WHERE views_count > 1000
       "сколько видео опубликовано креатором с id X" → SELECT COUNT(*) FROM videos WHERE creator_id = 'X'

    4. Для JOIN между таблицами (когда нужны данные и из videos, и из snapshots):
       "сколько новых просмотров получили видео, опубликованные 1 ноября" → 
       SELECT SUM(vs.delta_views_count) FROM video_snapshots vs
       JOIN videos v ON vs.video_id = v.id
       WHERE v.video_created_at >= '2025-11-01' AND v.video_created_at < '2025-11-02'
       AND vs.created_at >= CURRENT_DATE - INTERVAL '1 day' AND vs.created_at < CURRENT_DATE

    ВАЖНО: 
    - НИКОГДА не используй функции, которые не поддерживаются PostgreSQL (например, DATE_FORMAT)
    - НИКОГДА не используй LIMIT, если только это не COUNT для подсчета количества
    - ВСЕГДА используй правильные временные границы (начало и конец периода)
    - Для получения "вчера" используй: WHERE created_at >= CURRENT_DATE - INTERVAL '1 day' AND created_at < CURRENT_DATE
    - Для получения "сегодня" используй: WHERE created_at >= CURRENT_DATE AND created_at < CURRENT_DATE + INTERVAL '1 day'

    ПРИМЕРЫ ПРАВИЛЬНЫХ ЗАПРОСОВ:
    "сколько просмотров добавилось 29 ноября 2025 года?" → SELECT SUM(delta_views_count) FROM video_snapshots WHERE created_at >= '2025-11-29' AND created_at < '2025-11-30'
    "сколько видео опубликовано 27 ноября 2025?" → SELECT COUNT(*) FROM videos WHERE video_created_at >= '2025-11-27' AND video_created_at < '2025-11-28'
    "сколько всего лайков у всех видео?" → SELECT SUM(likes_count) FROM videos
    "сколько новых комментариев за последние 24 часа?" → SELECT SUM(delta_comments_count) FROM video_snapshots WHERE created_at >= NOW() - INTERVAL '24 hours'
    
    ВАЖНЕЙШЕЕ ПРАВИЛО:
    ДАТА ПУБЛИКАЦИИ видео (когда выложено) — video_created_at в "videos"
    ДАТА ПРИРОСТА (когда пришли просмотры) — created_at в "video_snapshots"
    ЕСЛИ В ВОПРОСЕ "ВЫРОСЛИ", "ДОБАВИЛОСЬ", "НОВЫЕ" ЗА ДАТУ — ЭТО ВСЕГДА delta_* из snapshots по created_at, НЕ по дате публикации!

    ПОМНИ: ВСЕГДА возвращай ТОЛЬКО SQL-запрос без какого-либо дополнительного текста или форматирования.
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

    return sql