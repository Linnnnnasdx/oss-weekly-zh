"""Tests for the SQLite schema and initialisation helpers."""

from __future__ import annotations

import sqlite3

import pytest

from app.db import connect, init_db, sqlite_path_from_url, table_counts


@pytest.fixture()
def conn() -> sqlite3.Connection:
    connection = connect("sqlite:///:memory:")
    init_db(connection)
    yield connection
    connection.close()


def test_init_creates_core_tables_and_seeds_categories(conn: sqlite3.Connection) -> None:
    tables = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    assert {"categories", "issues", "projects", "issue_projects",
            "star_snapshots"} <= tables

    slugs = [
        row["slug"]
        for row in conn.execute(
            "SELECT slug FROM categories ORDER BY sort_order"
        )
    ]
    assert slugs == ["ai", "devtools", "frontend", "backend", "data",
                     "security", "desktop", "mobile", "games", "devops",
                     "self-hosted", "other"]
    assert table_counts(conn)["categories"] == 12


def test_init_is_idempotent(conn: sqlite3.Connection) -> None:
    init_db(conn)
    init_db(conn)
    assert table_counts(conn)["categories"] == 12


def test_project_can_appear_in_two_issues_with_separate_snapshots(
    conn: sqlite3.Connection,
) -> None:
    category_id = conn.execute(
        "SELECT id FROM categories WHERE slug = 'devtools'"
    ).fetchone()["id"]
    project_id = conn.execute(
        """
        INSERT INTO projects (owner, name, full_name, html_url, category_id, stars_total)
        VALUES ('example', 'tool', 'example/tool',
                'https://github.com/example/tool', ?, 1200)
        """,
        (category_id,),
    ).lastrowid

    for number, week, rank, gained in ((0, 51, 3, 300), (1, 52, 1, 450)):
        issue_id = conn.execute(
            """
            INSERT INTO issues (issue_number, year, week, slug,
                                period_start, period_end)
            VALUES (?, 2026, ?, ?, '2026-12-14', '2026-12-20')
            """,
            (number, week, f"2026-W{week}"),
        ).lastrowid
        conn.execute(
            """
            INSERT INTO issue_projects
                (issue_id, project_id, rank, stars_at_issue, stars_gained_week,
                 summary_zh, audience_zh, verdict_zh)
            VALUES (?, ?, ?, 1200, ?, '這是什麼', '適合誰', '值得試')
            """,
            (issue_id, project_id, rank, gained),
        )

    rows = conn.execute(
        "SELECT rank, stars_gained_week FROM issue_projects ORDER BY rank"
    ).fetchall()
    assert [(row["rank"], row["stars_gained_week"]) for row in rows] == [
        (1, 450),
        (3, 300),
    ]


def test_rank_is_unique_within_an_issue(conn: sqlite3.Connection) -> None:
    issue_id = conn.execute(
        """
        INSERT INTO issues (issue_number, year, week, slug, period_start, period_end)
        VALUES (0, 2026, 51, '2026-W51', '2026-12-14', '2026-12-20')
        """
    ).lastrowid
    project_ids = []
    for name in ("one", "two"):
        project_ids.append(
            conn.execute(
                """
                INSERT INTO projects (owner, name, full_name, html_url)
                VALUES ('example', ?, ?, ?)
                """,
                (name, f"example/{name}", f"https://github.com/example/{name}"),
            ).lastrowid
        )

    conn.execute(
        "INSERT INTO issue_projects (issue_id, project_id, rank) VALUES (?, ?, 1)",
        (issue_id, project_ids[0]),
    )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO issue_projects (issue_id, project_id, rank) VALUES (?, ?, 1)",
            (issue_id, project_ids[1]),
        )


def test_foreign_keys_are_enforced(conn: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            """
            INSERT INTO projects (owner, name, full_name, html_url, category_id)
            VALUES ('example', 'tool', 'example/tool',
                    'https://github.com/example/tool', 9999)
            """
        )


def test_published_issue_requires_published_at(conn: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            """
            INSERT INTO issues (issue_number, year, week, slug,
                                period_start, period_end, status)
            VALUES (1, 2026, 52, '2026-W52',
                    '2026-12-21', '2026-12-27', 'published')
            """
        )


def test_sqlite_path_from_url() -> None:
    assert sqlite_path_from_url("sqlite:///./oss_weekly.db") == "./oss_weekly.db"
    assert sqlite_path_from_url("sqlite:////tmp/oss.db") == "/tmp/oss.db"
    assert sqlite_path_from_url("sqlite:///:memory:") == ":memory:"
    with pytest.raises(ValueError):
        sqlite_path_from_url("postgresql://localhost/oss")


def test_star_snapshots_one_row_per_project_per_day(conn: sqlite3.Connection) -> None:
    project_id = conn.execute(
        "INSERT INTO projects (owner, name, full_name, html_url)"
        " VALUES ('example', 'tool', 'example/tool',"
        "         'https://github.com/example/tool')"
    ).lastrowid
    for day, stars in (("2026-12-21", 100), ("2026-12-28", 450)):
        conn.execute(
            "INSERT INTO star_snapshots (project_id, snapshot_on, stars_total)"
            " VALUES (?, ?, ?)",
            (project_id, day, stars),
        )
    # Weekly growth is the difference between the two snapshots.
    growth = conn.execute(
        "SELECT (SELECT stars_total FROM star_snapshots"
        "        WHERE project_id = ? AND snapshot_on = '2026-12-28')"
        "     - (SELECT stars_total FROM star_snapshots"
        "        WHERE project_id = ? AND snapshot_on = '2026-12-21')",
        (project_id, project_id),
    ).fetchone()[0]
    assert growth == 350
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO star_snapshots (project_id, snapshot_on, stars_total)"
            " VALUES (?, '2026-12-28', 999)",
            (project_id,),
        )
