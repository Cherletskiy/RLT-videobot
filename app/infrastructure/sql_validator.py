import re

from app.application.dto import ValidationResult

ALLOWED_TABLES = {"videos", "video_snapshots"}
ALLOWED_FUNCTIONS = {"count", "sum", "avg", "min", "max", "coalesce"}
FORBIDDEN_KEYWORDS = (
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "CREATE",
    "EXEC",
    "TRUNCATE",
    "MERGE",
    "CALL",
    "COPY",
    "GRANT",
    "REVOKE",
    "UNION",
    "INTERSECT",
    "EXCEPT",
    "WITH",
)
FORBIDDEN_PATTERNS = (
    (r"\bpg_catalog\b", "system schemas are not allowed"),
    (r"\binformation_schema\b", "system schemas are not allowed"),
    (r"\bpg_[a-z0-9_]+\b", "system functions are not allowed"),
    (r";", "multiple statements are not allowed"),
    (r"--", "sql comments are not allowed"),
    (r"/\*", "sql comments are not allowed"),
)


class ReadOnlySqlValidator:
    def validate(self, sql: str) -> ValidationResult:
        normalized_sql = sql.strip()
        sql_upper = normalized_sql.upper()
        if not sql_upper.startswith("SELECT"):
            return ValidationResult(ok=False, reason="only SELECT statements are allowed")

        for keyword in FORBIDDEN_KEYWORDS:
            if re.search(rf"\b{keyword}\b", sql_upper):
                return ValidationResult(
                    ok=False,
                    reason=f"forbidden keyword detected: {keyword.lower()}",
                )

        for pattern, reason in FORBIDDEN_PATTERNS:
            if re.search(pattern, normalized_sql, flags=re.IGNORECASE):
                return ValidationResult(ok=False, reason=reason)

        matches = re.findall(
            r"\b(from|join)\s+([a-z_][a-z0-9_\.]*)",
            normalized_sql.lower(),
        )
        referenced_tables = {name for _, name in matches}
        if not referenced_tables:
            return ValidationResult(ok=False, reason="no allowed tables were referenced")

        if not referenced_tables.issubset(ALLOWED_TABLES):
            forbidden_tables = ", ".join(sorted(referenced_tables - ALLOWED_TABLES))
            return ValidationResult(
                ok=False,
                reason=f"forbidden table referenced: {forbidden_tables}",
            )

        function_names = {
            match.group(1).lower()
            for match in re.finditer(r"\b([a-z_][a-z0-9_]*)\s*\(", normalized_sql)
        }
        invalid_functions = sorted(name for name in function_names if name not in ALLOWED_FUNCTIONS)
        if invalid_functions:
            return ValidationResult(
                ok=False,
                reason=f"forbidden function used: {', '.join(invalid_functions)}",
            )

        if len(normalized_sql) > 1000:
            return ValidationResult(ok=False, reason="query is too long")

        return ValidationResult(ok=True)
