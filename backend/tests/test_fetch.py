"""Tests for the GitHub candidate fetcher (no network: opener is faked)."""

from __future__ import annotations

import io
import json
import sqlite3
import urllib.parse
from datetime import date

import pytest

from app.db import connect, init_db
from app.fetch import (
    FetchError,
    build_query,
    classify_candidate,
    fetch_candidates,
    normalise,
    upsert_candidates,
)


def make_item(**overrides):
    item = {
        "id": 12345,
        "name": "tool",
        "full_name": "example/tool",
        "owner": {"login": "example"},
        "html_url": "https://github.com/example/tool",
        "description": "A useful tool",
        "homepage": "https://example.dev",
        "language": "Python",
        "license": {"spdx_id": "MIT"},
        "topics": ["cli", "python"],
        "stargazers_count": 1500,
        "forks_count": 42,
        "open_issues_count": 7,
        "archived": False,
        "pushed_at": "2026-12-24T10:00:00Z",
    }
    item.update(overrides)
    return item


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def fake_opener(pages, seen_urls=None):
    """Return an opener serving the given pages of items in order."""
    queue = list(pages)

    def opener(request):
        if seen_urls is not None:
            seen_urls.append(request.full_url)
        items = queue.pop(0) if queue else []
        body = json.dumps({"total_count": len(items), "items": items})
        return FakeResponse(body.encode("utf-8"))

    return opener


@pytest.fixture()
def conn() -> sqlite3.Connection:
    connection = connect("sqlite:///:memory:")
    init_db(connection)
    yield connection
    connection.close()


def test_build_query_uses_recent_creation_window():
    query = build_query(days=7, min_stars=50, today=date(2026, 12, 25))
    assert query == (
        "created:>=2026-12-18 stars:>=50 archived:false fork:false"
    )
    assert "language:Python" in build_query(language="Python")
    assert "topic:cli" in build_query(topic="cli")
    with pytest.raises(ValueError):
        build_query(days=0)


def test_normalise_coerces_nulls_to_empty_strings():
    cand = normalise(
        make_item(description=None, homepage=None, language=None,
                  license=None, topics=None)
    )
    assert cand.description == cand.homepage == cand.language == ""
    assert cand.license_spdx == ""
    assert cand.topics == ()
    assert cand.full_name == "example/tool"


def test_fetch_pages_until_limit():
    urls = []
    page1 = [make_item(id=i, name=f"r{i}", full_name=f"example/r{i}")
             for i in range(2)]
    page2 = [make_item(id=99, name="r99", full_name="example/r99")]
    candidates = fetch_candidates(
        "stars:>=50", limit=3, opener=fake_opener([page1, page2], urls)
    )
    assert [c.github_id for c in candidates] == [0, 1, 99]
    params = [urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
              for u in urls]
    assert [p["page"] for p in params] == [["1"], ["2"]]
    assert all(p["sort"] == ["stars"] for p in params)


def test_fetch_stops_on_empty_page_and_rejects_bad_payload():
    assert fetch_candidates("q", opener=fake_opener([[]])) == []

    def bad_opener(request):
        return FakeResponse(b'{"message": "nope"}')

    with pytest.raises(FetchError):
        fetch_candidates("q", opener=bad_opener)


def test_upsert_inserts_then_updates_and_keeps_category(conn):
    cand = normalise(make_item())
    assert upsert_candidates(conn, [cand], fetched_at="2026-12-25T02:00:00Z") == (1, 0)

    category_id = conn.execute(
        "SELECT id FROM categories WHERE slug = 'devtools'"
    ).fetchone()["id"]
    conn.execute(
        "UPDATE projects SET category_id = ? WHERE full_name = 'example/tool'",
        (category_id,),
    )
    conn.commit()

    refreshed = normalise(make_item(stargazers_count=2000, description="New"))
    assert upsert_candidates(
        conn, [refreshed], fetched_at="2026-12-26T02:00:00Z"
    ) == (0, 1)

    rows = conn.execute("SELECT * FROM projects").fetchall()
    assert len(rows) == 1
    row = rows[0]
    assert row["stars_total"] == 2000
    assert row["description"] == "New"
    assert row["category_id"] == category_id  # editorial state preserved
    assert row["fetched_at"] == "2026-12-26T02:00:00Z"
    assert json.loads(row["topics"]) == ["cli", "python"]


def test_upsert_matches_manual_row_by_full_name(conn):
    # A curated row added before its first fetch has no github_id yet.
    conn.execute(
        "INSERT INTO projects (owner, name, full_name, html_url)"
        " VALUES ('example', 'tool', 'example/tool',"
        "         'https://github.com/example/tool')"
    )
    conn.commit()
    assert upsert_candidates(conn, [normalise(make_item())]) == (0, 1)
    row = conn.execute("SELECT github_id, stars_total FROM projects").fetchone()
    assert (row["github_id"], row["stars_total"]) == (12345, 1500)


def test_classify_uses_topics_and_keywords_not_topics_alone():
    # Topic signal.
    assert classify_candidate("x", "", ["self-hosted"]) == "self-hosted"
    assert classify_candidate("x", "", ["android"]) == "mobile"
    # No topics: name/description keywords still classify.
    assert classify_candidate("k8s-watcher", "Kubernetes monitoring") == "devops"
    assert classify_candidate("notes", "A desktop app for note-taking") == "desktop"
    assert classify_candidate("quest", "A roguelike video game") == "games"
    assert classify_candidate("vault", "Password manager with encryption") == "security"
    assert classify_candidate("engine", "LLM inference engine") == "ai"
    # Specific shelf wins ties: self-hosted beats ai.
    assert classify_candidate(
        "chat", "Self-hosted LLM chat", ["ai", "self-hosted"]
    ) == "self-hosted"
    # No signal at all -> other (label only, never ranked).
    assert classify_candidate("thing", "Something entirely different") == "other"


def test_upsert_classifies_and_records_star_snapshot(conn):
    cand = normalise(make_item(
        name="homelab", full_name="example/homelab",
        description="Self-hosted dashboard", topics=["homelab"],
    ))
    assert upsert_candidates(conn, [cand], fetched_at="2026-12-28T02:00:00Z") == (1, 0)
    row = conn.execute(
        "SELECT c.slug FROM projects p JOIN categories c"
        " ON c.id = p.category_id WHERE p.full_name = 'example/homelab'"
    ).fetchone()
    assert row["slug"] == "self-hosted"
    snaps = conn.execute(
        "SELECT snapshot_on, stars_total FROM star_snapshots"
    ).fetchall()
    assert [(r["snapshot_on"], r["stars_total"]) for r in snaps] == [
        ("2026-12-28", 1500)
    ]
    # Same-day refetch updates the snapshot instead of duplicating it.
    refreshed = normalise(make_item(
        name="homelab", full_name="example/homelab",
        description="Self-hosted dashboard", topics=["homelab"],
        stargazers_count=1700,
    ))
    upsert_candidates(conn, [refreshed], fetched_at="2026-12-28T09:00:00Z")
    snaps = conn.execute("SELECT stars_total FROM star_snapshots").fetchall()
    assert [r["stars_total"] for r in snaps] == [1700]
