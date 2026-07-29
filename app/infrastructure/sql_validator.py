import re


class ReadOnlySqlValidator:
    def validate(self, sql: str) -> bool:
        sql_upper = sql.strip().upper()
        if not sql_upper.startswith("SELECT"):
            return False

        dangerous_keywords = (
            "INSERT",
            "UPDATE",
            "DELETE",
            "DROP",
            "ALTER",
            "CREATE",
            "EXEC",
            "TRUNCATE",
        )
        if any(re.search(rf"\b{keyword}\b", sql_upper) for keyword in dangerous_keywords):
            return False

        found_tables = re.findall(r"\b(videos|video_snapshots)\b", sql.lower())
        return bool(found_tables)
