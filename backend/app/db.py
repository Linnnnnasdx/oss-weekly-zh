"""SQLite access for oss-weekly-zh.

Deliberately built on the standard-library ``sqlite3`` module: the data
model is small (categories, issues, projects, issue_projects and
star_snapshots), and keeping the schema in plain SQL (``schema.sql``) makes
it readable and portable if the project later moves to PostgreSQL.

Usage:
    python -m app.db            # create/update the database and seed categories
    python -m app.db --check    # print tables and row counts
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from app.config import Settings

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

# Fixed editorial categories from the project plan. Slugs are stable
# identifiers for URLs/API; name_zh is what readers see.
DEFAULT_CATEGORIES: tuple[tuple[str, str, str, int], ...] = (
    ("ai", "AI", "模型、agent 與 AI 應用工具", 10),
    ("devtools", "開發工具", "CLI、編輯器、建置與除錯工具", 20),
    ("frontend", "前端", "框架、UI 元件與瀏覽器工具", 30),
    ("backend", "後端", "伺服器、API 與基礎設施", 40),
    ("data", "資料", "資料庫、分析與資料管線", 50),
    ("security", "資安", "隱私、安全與稽核工具", 60),
    ("desktop", "桌面與生產力", "桌面 app、筆記與效率工具", 70),
    ("mobile", "行動裝置", "Android／iOS app 與行動工具", 80),
    ("games", "遊戲", "遊戲本體、引擎與模組", 90),
    ("devops", "DevOps 與基礎設施", "部署、容器、監控與基礎設施", 100),
    ("self-hosted", "自架服務", "可自行架設的服務與 homelab 工具", 110),
    ("other", "其他", "不屬於以上分類、但值得介紹的專案（只作標籤，不做分類榜）", 120),
)


def sqlite_path_from_url(database_url: str) -> str:
    """Turn a ``sqlite:///`` URL into a filesystem path (or ``:memory:``).

    Only SQLite is supported at this stage; anything else is a
    configuration error worth failing loudly on.
    """
    prefix = "sqlite:///"
    if database_url == "sqlite:///:memory:":
        return ":memory:"
    if not database_url.startswith(prefix):
        raise ValueError(
            f"unsupported database_url {database_url!r}: "
            "only sqlite:/// URLs are supported for now"
        )
    path = database_url[len(prefix):]
    if not path:
        raise ValueError("database_url has no path: expected sqlite:///./oss_weekly.db")
    return path


def connect(database_url: str) -> sqlite3.Connection:
    """Open a connection with foreign keys on and dict-like rows."""
    path = sqlite_path_from_url(database_url)
    if path != ":memory:":
        Path(path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    # SQLite defaults foreign_keys to OFF per connection; without this
    # the REFERENCES clauses in schema.sql would not be enforced.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create tables/indexes/triggers if missing, then seed categories.

    Idempotent: safe to run on every startup.
    """
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    seed_categories(conn)
    conn.commit()


def seed_categories(conn: sqlite3.Connection) -> None:
    """Insert the fixed categories; existing rows keep their edits."""
    conn.executemany(
        """
        INSERT INTO categories (slug, name_zh, description, sort_order)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (slug) DO NOTHING
        """,
        DEFAULT_CATEGORIES,
    )


def table_counts(conn: sqlite3.Connection) -> dict[str, int]:
    """Row counts for the four core tables (used by --check and tests)."""
    counts: dict[str, int] = {}
    for table in ("categories", "issues", "projects", "issue_projects",
                  "star_snapshots"):
        row = conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()
        counts[table] = int(row["n"])
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="oss-weekly-zh database helper")
    parser.add_argument(
        "--check",
        action="store_true",
        help="initialise, then print tables and row counts",
    )
    args = parser.parse_args()

    settings = Settings.from_env()
    conn = connect(settings.database_url)
    try:
        init_db(conn)
        print(f"database ready: {settings.database_url}")
        if args.check:
            for table, count in table_counts(conn).items():
                print(f"  {table}: {count}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
