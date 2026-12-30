"""Tests for weekly-growth category rankings (in-memory DB, no network)."""

from __future__ import annotations

import sqlite3
from datetime import date

import pytest

from app.db import DEFAULT_CATEGORIES, connect, init_db
from app.rankings import (
    RANKED_CATEGORY_SLUGS,
    category_rankings,
    import_snapshot,
    render_markdown,
)

END = date(2027, 1, 4)  # a Monday; baseline cutoff is 2026-12-28


@pytest.fixture()
def conn() -> sqlite3.Connection:
    connection = connect("sqlite:///:memory:")
    init_db(connection)
    yield connection
    connection.close()


def add_project(conn, full_name, category, snapshots, *, archived=0):
    owner, name = full_name.split("/")
    conn.execute(
        "INSERT INTO projects (owner, name, full_name, html_url,"
        " language, is_archived, category_id)"
        " VALUES (?, ?, ?, ?, 'Python', ?,"
        "         (SELECT id FROM categories WHERE slug = ?))",
        (owner, name, full_name, f"https://github.com/{full_name}",
         archived, category),
    )
    project_id = conn.execute(
        "SELECT id FROM projects WHERE full_name = ?", (full_name,)
    ).fetchone()["id"]
    conn.executemany(
        "INSERT INTO star_snapshots (project_id, snapshot_on, stars_total)"
        " VALUES (?, ?, ?)",
        [(project_id, on, stars) for on, stars in snapshots],
    )
    conn.commit()
    return project_id


def test_ranked_slugs_match_seeded_categories():
    seeded = [slug for slug, *_ in DEFAULT_CATEGORIES if slug != "other"]
    assert list(RANKED_CATEGORY_SLUGS) == seeded


def test_growth_ranking_orders_by_gain_then_total(conn):
    add_project(conn, "a/fast", "ai",
                [("2026-12-28", 100), ("2027-01-04", 900)])   # +800
    add_project(conn, "b/slow", "ai",
                [("2026-12-28", 5000), ("2027-01-04", 5300)])  # +300
    add_project(conn, "c/flat", "ai",
                [("2026-12-28", 700), ("2027-01-04", 700)])    # +0, out
    add_project(conn, "d/down", "ai",
                [("2026-12-28", 700), ("2027-01-04", 650)])    # negative, out

    rankings = category_rankings(conn, end_on=END)
    ai = rankings["ai"]
    assert [(e.rank, e.full_name, e.stars_gained, e.basis) for e in ai] == [
        (1, "a/fast", 800, "growth"),
        (2, "b/slow", 300, "growth"),
    ]
    assert ai[0].baseline_on == "2026-12-28"
    assert ai[0].baseline_stars == 100
    # Every ranked category is present, thin weeks stay visible.
    assert set(rankings) == set(RANKED_CATEGORY_SLUGS)
    assert rankings["games"] == []


def test_new_project_uses_labelled_total_proxy(conn):
    add_project(conn, "new/hot", "games", [("2027-01-03", 1234)])
    games = category_rankings(conn, end_on=END)["games"]
    assert len(games) == 1
    assert games[0].stars_gained == 1234
    assert games[0].basis == "new_total_proxy"
    assert games[0].baseline_on is None


def test_stale_and_other_and_archived_never_rank(conn):
    # Newest snapshot is the baseline itself: no data inside the window.
    add_project(conn, "old/stale", "ai", [("2026-12-28", 9999)])
    add_project(conn, "misc/thing", "other",
                [("2026-12-28", 10), ("2027-01-04", 9999)])
    add_project(conn, "dead/repo", "ai",
                [("2026-12-28", 10), ("2027-01-04", 9999)], archived=1)
    rankings = category_rankings(conn, end_on=END)
    assert rankings["ai"] == []
    assert "other" not in rankings


def test_older_baseline_is_used_and_reported(conn):
    # Missed the 12-28 fetch; the 12-25 snapshot is the baseline and
    # the row says so, instead of dropping the project entirely.
    add_project(conn, "gap/repo", "data",
                [("2026-12-25", 200), ("2027-01-04", 500)])
    data = category_rankings(conn, end_on=END)["data"]
    assert data[0].stars_gained == 300
    assert data[0].baseline_on == "2026-12-25"


def test_limit_and_tie_break_are_deterministic(conn):
    for i in range(12):
        add_project(conn, f"o/r{i:02d}", "devtools",
                    [("2026-12-28", 0), ("2027-01-04", 100)])
    devtools = category_rankings(conn, end_on=END)["devtools"]
    assert len(devtools) == 10
    assert [e.full_name for e in devtools] == [
        f"o/r{i:02d}" for i in range(10)
    ]
    with pytest.raises(ValueError):
        category_rankings(conn, end_on=END, days=0)


def test_import_snapshot_rebuilds_baseline_idempotently(conn):
    payload = {
        "snapshot_on": "2026-12-28",
        "source": "test",
        "projects": [
            {"full_name": "x/tool", "stars_total": 400,
             "category": "devtools", "ranked_category": "devtools",
             "language": "Rust"},
            {"full_name": "y/mystery", "stars_total": 50,
             "category": "other", "ranked_category": None,
             "language": None},
            {"full_name": "malformed", "stars_total": 1},
        ],
    }
    assert import_snapshot(conn, payload) == (2, 2)
    assert import_snapshot(conn, payload) == (2, 2)  # rerun: no dupes
    assert conn.execute(
        "SELECT COUNT(*) AS n FROM star_snapshots"
    ).fetchone()["n"] == 2

    # A later fetch snapshot turns the imported baseline into growth.
    add_snapshot = conn.execute(
        "SELECT id FROM projects WHERE full_name = 'x/tool'"
    ).fetchone()["id"]
    conn.execute(
        "INSERT INTO star_snapshots (project_id, snapshot_on, stars_total)"
        " VALUES (?, '2027-01-04', 650)",
        (add_snapshot,),
    )
    conn.commit()
    devtools = category_rankings(conn, end_on=END)["devtools"]
    assert [(e.full_name, e.stars_gained, e.basis) for e in devtools] == [
        ("x/tool", 250, "growth")
    ]

    with pytest.raises(ValueError):
        import_snapshot(conn, {"projects": []})


def test_import_never_overwrites_editorial_category(conn):
    add_project(conn, "x/tool", "security", [("2027-01-04", 500)])
    import_snapshot(conn, {
        "snapshot_on": "2026-12-28",
        "projects": [{"full_name": "x/tool", "stars_total": 400,
                      "category": "devtools"}],
    })
    slug = conn.execute(
        "SELECT c.slug FROM projects p JOIN categories c"
        " ON c.id = p.category_id WHERE p.full_name = 'x/tool'"
    ).fetchone()["slug"]
    assert slug == "security"


def test_render_markdown_marks_proxy_rows(conn):
    add_project(conn, "a/fast", "ai",
                [("2026-12-28", 100), ("2027-01-04", 900)])
    add_project(conn, "new/hot", "ai", [("2027-01-03", 2000)])
    text = render_markdown(
        category_rankings(conn, end_on=END),
        end_on=END, category_names={"ai": "AI"},
    )
    assert "### AI" in text
    assert "+2,000 †" in text       # proxy row is marked
    assert "+800 |" in text          # measured growth is not
    assert "（本週無符合條件的專案）" in text  # empty category stays visible
