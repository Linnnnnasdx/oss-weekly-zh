"""Fetch trending-project candidates from the GitHub API into SQLite.

GitHub has no official "trending" API, so this script approximates it
with the Search API: repositories created within a recent window,
above a star floor, not archived and not forks, sorted by stars.
That surfaces fast-rising new projects; it is a candidate pool for
editorial selection, not the ranking itself. Final picks still go
through the plan's filters (no star-farming suspects, README present,
actively maintained, and a clear "適合誰 / 值不值得試" answer).

Only the standard library is used (``urllib``), so the fetcher runs
anywhere the backend does, with no extra dependency to keep updated.

Usage:
    python -m app.fetch                     # last 7 days, >=50 stars
    python -m app.fetch --days 30 --limit 30
    python -m app.fetch --language Python --topic cli
    python -m app.fetch --dry-run           # print only, write nothing

An optional ``GITHUB_TOKEN`` environment variable raises the Search
API rate limit (unauthenticated search allows 10 requests/minute,
authenticated 30). The token is read from the environment only and
is never stored in the database or printed.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

from app.config import Settings
from app.db import connect, init_db

SEARCH_URL = "https://api.github.com/search/repositories"
# GitHub caps search results at 1,000 and per_page at 100.
MAX_PER_PAGE = 100

# An opener takes a prepared Request and returns a response object with
# .read() and .headers. Injecting it keeps tests off the network.
Opener = Callable[[urllib.request.Request], Any]


class FetchError(RuntimeError):
    """The GitHub API request failed or returned unusable data."""


@dataclass(frozen=True)
class Candidate:
    """One repository, normalised to the ``projects`` table columns."""

    github_id: int
    owner: str
    name: str
    full_name: str
    html_url: str
    description: str
    homepage: str
    language: str
    license_spdx: str
    topics: tuple[str, ...]
    stars_total: int
    forks_count: int
    open_issues_count: int
    is_archived: bool
    pushed_at: str | None

# --- Category classification -------------------------------------------------
# One primary category per project, for the weekly category rankings.
# Topic tags alone are not enough (many repos have none, and supply in
# games/devops/security is thin), so scoring combines topics (strong
# signal) with name/description keywords (weaker). Ties break toward the
# more specific category: a self-hosted AI chat is "self-hosted" first,
# because that is the shelf readers browse for it.
CATEGORY_RULES: dict[str, tuple[frozenset[str], tuple[str, ...]]] = {
    "self-hosted": (
        frozenset({"self-hosted", "selfhosted", "homelab", "home-server"}),
        ("self-hosted", "self hosted", "homelab", "home server",
         "docker compose", "自架", "自托管"),
    ),
    "security": (
        frozenset({"security", "privacy", "encryption", "pentesting",
                   "vulnerability", "cybersecurity", "infosec"}),
        ("security", "privacy", "encrypt", "password manager",
         "vulnerab", "pentest", "malware", "firewall", "資安", "加密"),
    ),
    "devops": (
        frozenset({"devops", "kubernetes", "docker", "ci-cd", "monitoring",
                   "observability", "infrastructure", "terraform",
                   "deployment", "sre"}),
        ("kubernetes", "k8s", "docker", "devops", "ci/cd", "deployment",
         "monitoring", "observability", "infrastructure as code",
         "terraform", "load balancer", "reverse proxy", "監控", "部署"),
    ),
    "mobile": (
        frozenset({"android", "ios", "mobile", "react-native", "flutter",
                   "kotlin-multiplatform"}),
        ("android app", "ios app", "for android", "for ios",
         "mobile app", "iphone", "ipad", "手機", "行動裝置"),
    ),
    "games": (
        frozenset({"game", "games", "gamedev", "game-engine", "gaming",
                   "godot", "unity", "emulator"}),
        ("game engine", "video game", "roguelike", "platformer",
         "emulator", "遊戲", "模擬器"),
    ),
    "desktop": (
        frozenset({"desktop-app", "desktop", "productivity", "notes",
                   "note-taking", "electron", "tauri", "windows-app",
                   "macos-app", "linux-app"}),
        ("desktop app", "for windows", "for macos", "for linux",
         "note-taking", "notes app", "productivity", "桌面", "筆記"),
    ),
    "ai": (
        frozenset({"ai", "llm", "machine-learning", "deep-learning",
                   "ai-agent", "agents", "rag", "nlp", "computer-vision",
                   "generative-ai", "chatgpt", "openai"}),
        ("llm", "ai agent", "machine learning", "deep learning",
         "neural", "inference", "chatbot", "rag ", "embedding",
         "人工智慧", "大模型", "推論引擎"),
    ),
    "data": (
        frozenset({"database", "data", "etl", "analytics", "data-pipeline",
                   "sql", "data-visualization", "big-data"}),
        ("database", "data pipeline", "etl", "analytics", "sql ",
         "data extraction", "web scraping", "資料庫", "資料管線"),
    ),
    "frontend": (
        frozenset({"frontend", "react", "vue", "css", "ui", "ui-components",
                   "nextjs", "svelte", "web-components", "design-system"}),
        ("ui component", "component library", "css ", "react ",
         "vue ", "frontend", "design system", "前端"),
    ),
    "backend": (
        frozenset({"backend", "api", "web-framework", "server", "rest-api",
                   "graphql", "microservices"}),
        ("web framework", "rest api", "graphql", "api server",
         "backend", "http server", "後端"),
    ),
    "devtools": (
        frozenset({"cli", "developer-tools", "devtools", "editor",
                   "terminal", "compiler", "linter", "debugger",
                   "build-tool", "code-editor"}),
        ("cli ", "command-line", "command line", "terminal", "editor",
         "compiler", "linter", "debugger", "developer tool",
         "開發工具", "編輯器"),
    ),
}

# Tie-break order: most specific shelf first.
_CATEGORY_PRIORITY = tuple(CATEGORY_RULES)


def classify_candidate(
    name: str,
    description: str,
    topics: Sequence[str] = (),
) -> str:
    """Return the primary category slug for one repository.

    Topics score 3, a keyword in the name scores 2, in the description 1.
    No signal at all falls back to ``other`` (a label, never ranked).
    """
    topic_set = {t.lower() for t in topics}
    name_l = name.lower().replace("-", " ").replace("_", " ")
    desc_l = (description or "").lower()
    best_slug, best_score = "other", 0
    for slug in _CATEGORY_PRIORITY:
        rule_topics, keywords = CATEGORY_RULES[slug]
        score = 3 * len(topic_set & rule_topics)
        for kw in keywords:
            if kw in name_l:
                score += 2
            elif kw in desc_l:
                score += 1
        if score > best_score:
            best_slug, best_score = slug, score
    return best_slug


def build_query(
    *,
    days: int = 7,
    min_stars: int = 50,
    language: str | None = None,
    topic: str | None = None,
    today: date | None = None,
) -> str:
    """Build the Search API query string for recent, rising repos.

    ``created:>=`` is the trending proxy: a repo that collected many
    stars shortly after creation is rising now, whereas an all-time
    star sort just returns the same famous projects every week.
    """
    if days < 1:
        raise ValueError("days must be >= 1")
    if min_stars < 0:
        raise ValueError("min_stars must be >= 0")
    since = (today or date.today()) - timedelta(days=days)
    parts = [
        f"created:>={since.isoformat()}",
        f"stars:>={min_stars}",
        "archived:false",
        "fork:false",
    ]
    if language:
        parts.append(f"language:{language}")
    if topic:
        parts.append(f"topic:{topic}")
    return " ".join(parts)


def normalise(item: Mapping[str, Any]) -> Candidate:
    """Map one Search API item onto the ``projects`` columns.

    The API uses ``null`` for missing description/homepage/language/
    license; the schema stores empty strings, so coerce here once.
    """
    owner = (item.get("owner") or {}).get("login", "")
    name = item.get("name", "")
    full_name = item.get("full_name") or f"{owner}/{name}"
    license_info = item.get("license") or {}
    return Candidate(
        github_id=int(item["id"]),
        owner=owner,
        name=name,
        full_name=full_name,
        html_url=item.get("html_url", ""),
        description=item.get("description") or "",
        homepage=item.get("homepage") or "",
        language=item.get("language") or "",
        license_spdx=license_info.get("spdx_id") or "",
        topics=tuple(item.get("topics") or ()),
        stars_total=int(item.get("stargazers_count") or 0),
        forks_count=int(item.get("forks_count") or 0),
        open_issues_count=int(item.get("open_issues_count") or 0),
        is_archived=bool(item.get("archived")),
        pushed_at=item.get("pushed_at"),
    )


def fetch_candidates(
    query: str,
    *,
    limit: int = 50,
    token: str | None = None,
    opener: Opener | None = None,
) -> list[Candidate]:
    """Run the search, paging until ``limit`` candidates are collected."""
    if limit < 1:
        raise ValueError("limit must be >= 1")
    open_url = opener or urllib.request.urlopen
    candidates: list[Candidate] = []
    page = 1
    while len(candidates) < limit:
        params = urllib.parse.urlencode(
            {
                "q": query,
                "sort": "stars",
                "order": "desc",
                "per_page": min(MAX_PER_PAGE, limit - len(candidates)),
                "page": page,
            }
        )
        request = urllib.request.Request(
            f"{SEARCH_URL}?{params}",
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "oss-weekly-zh (candidate fetcher)",
                **({"Authorization": f"Bearer {token}"} if token else {}),
            },
        )
        try:
            with open_url(request) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = ""
            if exc.code in (403, 429):
                detail = (
                    " (rate limit likely; set GITHUB_TOKEN to raise it)"
                )
            raise FetchError(
                f"GitHub API returned HTTP {exc.code}{detail}"
            ) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise FetchError(f"could not reach GitHub API: {exc}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise FetchError("GitHub API returned invalid JSON") from exc

        items = payload.get("items")
        if not isinstance(items, list):
            raise FetchError("GitHub API response has no 'items' list")
        if not items:
            break
        candidates.extend(normalise(item) for item in items)
        page += 1
    return candidates[:limit]


def upsert_candidates(
    conn: sqlite3.Connection,
    candidates: Sequence[Candidate],
    *,
    fetched_at: str | None = None,
) -> tuple[int, int]:
    """Insert new candidates and refresh known ones; return (new, updated).

    Matching is by ``github_id`` first (stable across renames), then by
    ``full_name`` (a manually curated row may exist before its first
    fetch). Editorial state is preserved: an existing non-``other``
    ``category_id`` is never overwritten, so re-fetching cannot undo a
    manual classification; unclassified rows get ``classify_candidate``.
    Every upsert also records a ``star_snapshots`` row for the fetch
    date, which is what weekly-growth category rankings are built on.
    """
    stamp = fetched_at or datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    inserted = updated = 0
    for cand in candidates:
        row = conn.execute(
            "SELECT id, category_id FROM projects"
            " WHERE github_id = ? OR full_name = ?"
            " ORDER BY (github_id = ?) DESC LIMIT 1",
            (cand.github_id, cand.full_name, cand.github_id),
        ).fetchone()
        values = (
            cand.github_id,
            cand.owner,
            cand.name,
            cand.full_name,
            cand.html_url,
            cand.description,
            cand.homepage,
            cand.language,
            cand.license_spdx,
            json.dumps(list(cand.topics), ensure_ascii=False),
            cand.stars_total,
            cand.forks_count,
            cand.open_issues_count,
            int(cand.is_archived),
            cand.pushed_at,
            stamp,
        )
        if row is None:
            conn.execute(
                """
                INSERT INTO projects (
                    github_id, owner, name, full_name, html_url,
                    description, homepage, language, license_spdx,
                    topics, stars_total, forks_count, open_issues_count,
                    is_archived, pushed_at, fetched_at, category_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                          (SELECT id FROM categories WHERE slug = ?))
                """,
                (*values, classify_candidate(
                    cand.name, cand.description, cand.topics)),
            )
            project_id = conn.execute(
                "SELECT id FROM projects WHERE github_id = ?",
                (cand.github_id,),
            ).fetchone()["id"]
            inserted += 1
        else:
            conn.execute(
                """
                UPDATE projects SET
                    github_id = ?, owner = ?, name = ?, full_name = ?,
                    html_url = ?, description = ?, homepage = ?,
                    language = ?, license_spdx = ?, topics = ?,
                    stars_total = ?, forks_count = ?,
                    open_issues_count = ?, is_archived = ?,
                    pushed_at = ?, fetched_at = ?
                WHERE id = ?
                """,
                (*values, row["id"]),
            )
            project_id = row["id"]
            # Fill in classification only where nobody has decided yet:
            # NULL, or the catch-all 'other' label.
            conn.execute(
                """
                UPDATE projects SET category_id =
                    (SELECT id FROM categories WHERE slug = ?)
                WHERE id = ? AND (category_id IS NULL OR category_id =
                    (SELECT id FROM categories WHERE slug = 'other'))
                """,
                (classify_candidate(cand.name, cand.description,
                                    cand.topics), project_id),
            )
            updated += 1
        conn.execute(
            """
            INSERT INTO star_snapshots (project_id, snapshot_on, stars_total)
            VALUES (?, ?, ?)
            ON CONFLICT (project_id, snapshot_on)
            DO UPDATE SET stars_total = excluded.stars_total
            """,
            (project_id, stamp[:10], cand.stars_total),
        )
    conn.commit()
    return inserted, updated


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch GitHub trending candidates into SQLite"
    )
    parser.add_argument("--days", type=int, default=7,
                        help="created within the last N days (default 7)")
    parser.add_argument("--min-stars", type=int, default=50,
                        help="minimum stars (default 50)")
    parser.add_argument("--limit", type=int, default=50,
                        help="max candidates to fetch (default 50)")
    parser.add_argument("--language", help="only this language, e.g. Python")
    parser.add_argument("--topic", help="only this topic, e.g. cli")
    parser.add_argument("--dry-run", action="store_true",
                        help="print candidates without writing to the DB")
    parser.add_argument("--database-url",
                        help="override OSS_WEEKLY_DATABASE_URL")
    args = parser.parse_args(argv)

    query = build_query(
        days=args.days,
        min_stars=args.min_stars,
        language=args.language,
        topic=args.topic,
    )
    try:
        candidates = fetch_candidates(
            query,
            limit=args.limit,
            token=os.getenv("GITHUB_TOKEN") or None,
        )
    except FetchError as exc:
        print(f"fetch failed: {exc}", file=sys.stderr)
        return 1

    print(f"query: {query}")
    print(f"candidates: {len(candidates)}")
    for cand in candidates:
        print(f"  ★{cand.stars_total:>6}  {cand.full_name}"
              f"  [{cand.language or '-'}]  {cand.description[:60]}")

    if args.dry_run:
        print("dry-run: nothing written")
        return 0

    settings = Settings.from_env()
    conn = connect(args.database_url or settings.database_url)
    try:
        init_db(conn)
        inserted, updated = upsert_candidates(conn, candidates)
    finally:
        conn.close()
    print(f"stored: {inserted} new, {updated} updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
