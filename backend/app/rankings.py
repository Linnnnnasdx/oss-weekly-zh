"""Weekly-growth category rankings from star snapshots.

The category charts (11 categories, Top 10 each) rank by stars gained
in the last ``days`` days, not by total stars: totals would freeze the
same famous projects on top every week. Issue 2026-W53 had no earlier
baseline, so it used total stars of newly created repos as a proxy;
from the next issue on, this module computes real growth from the
``star_snapshots`` table (one row per project per day, written by
``app.fetch`` and by :func:`import_snapshot`).

Semantics, deliberately explicit because the published numbers must be
auditable:

* ``current`` is the project's latest snapshot on or before ``end_on``,
  and it must fall inside the window (after ``end_on - days``). A
  project whose newest snapshot is older than the window is stale data,
  not a slow grower, so it is excluded.
* ``baseline`` is the latest snapshot on or before ``end_on - days``.
  An older baseline is accepted (a missed fetch day should not wipe a
  week of rankings) but the actual baseline date is reported per row.
* A project with no baseline at all is new to the pool. Its growth is
  reported as its current total with ``basis="new_total_proxy"`` --
  the same proxy the first issue used, labelled so editors can spot
  and sanity-check it instead of mistaking it for measured growth.
* Archived projects and the ``other`` label never rank (``other`` is a
  tag, not a chart). Only positive growth ranks by default.
* Ties break by total stars, then ``full_name``, so reruns on the same
  data produce byte-identical charts.

Only the standard library is used, and the core functions take an open
SQLite connection, so tests run against an in-memory database with no
network and no FastAPI import.

Usage:
    python -m app.rankings --import-snapshot ../data/snapshots/2026-12-28.json
    python -m app.rankings --end 2027-01-04              # Markdown charts
    python -m app.rankings --end 2027-01-04 --format json
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Mapping, Sequence

# Charts in display order (mirrors db.DEFAULT_CATEGORIES sort_order,
# minus "other"). Kept here so this module stays importable without
# the rest of the backend; a test pins the two lists together.
RANKED_CATEGORY_SLUGS: tuple[str, ...] = (
    "ai",
    "devtools",
    "frontend",
    "backend",
    "data",
    "security",
    "desktop",
    "mobile",
    "games",
    "devops",
    "self-hosted",
)


@dataclass(frozen=True)
class RankedProject:
    """One row of a category chart, with its growth provenance."""

    rank: int
    category: str
    full_name: str
    html_url: str
    description: str
    language: str
    stars_total: int
    stars_gained: int
    # "growth" = measured against a baseline snapshot;
    # "new_total_proxy" = no baseline, total used as the proxy.
    basis: str
    baseline_on: str | None
    baseline_stars: int | None
    snapshot_on: str


def import_snapshot(
    conn: sqlite3.Connection, payload: Mapping[str, Any]
) -> tuple[int, int]:
    """Load a ``data/snapshots/YYYY-MM-DD.json`` export into the DB.

    The weekly JSON export is the baseline that survives outside any
    single database, so a fresh DB must be able to rebuild its growth
    rankings from it. Projects are matched by ``full_name``; unknown
    ones are created as stubs (owner/name/url/language/category from
    the export) for the next fetch to enrich. An existing project's
    category is only filled when it has none or ``other`` -- importing
    a baseline never undoes an editorial classification, matching the
    rule in ``app.fetch.upsert_candidates``.

    Returns ``(projects_seen, snapshots_written)``. Re-importing the
    same file is idempotent: the snapshot row is upserted.
    """
    snapshot_on = payload.get("snapshot_on")
    projects = payload.get("projects")
    if not isinstance(snapshot_on, str) or not isinstance(projects, list):
        raise ValueError(
            "snapshot payload needs 'snapshot_on' (str) and 'projects' (list)"
        )
    date.fromisoformat(snapshot_on)  # raises ValueError on a bad date
    source = str(payload.get("source") or "snapshot-import")

    seen = written = 0
    for entry in projects:
        full_name = entry.get("full_name") or ""
        owner, sep, name = full_name.partition("/")
        if not sep or not owner or not name:
            continue  # malformed row: skip, never guess an identity
        stars = int(entry.get("stars_total") or 0)
        category = entry.get("ranked_category") or entry.get("category")
        row = conn.execute(
            "SELECT id FROM projects WHERE full_name = ?", (full_name,)
        ).fetchone()
        if row is None:
            conn.execute(
                """
                INSERT INTO projects (
                    owner, name, full_name, html_url, language,
                    stars_total, category_id
                ) VALUES (?, ?, ?, ?, ?, ?,
                          (SELECT id FROM categories WHERE slug = ?))
                """,
                (
                    owner,
                    name,
                    full_name,
                    f"https://github.com/{full_name}",
                    entry.get("language") or "",
                    stars,
                    category,
                ),
            )
            project_id = conn.execute(
                "SELECT id FROM projects WHERE full_name = ?", (full_name,)
            ).fetchone()[0]
        else:
            project_id = row[0]
            if category:
                conn.execute(
                    """
                    UPDATE projects SET category_id =
                        (SELECT id FROM categories WHERE slug = ?)
                    WHERE id = ? AND (category_id IS NULL OR category_id =
                        (SELECT id FROM categories WHERE slug = 'other'))
                    """,
                    (category, project_id),
                )
        conn.execute(
            """
            INSERT INTO star_snapshots
                (project_id, snapshot_on, stars_total, source)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (project_id, snapshot_on)
            DO UPDATE SET stars_total = excluded.stars_total,
                          source = excluded.source
            """,
            (project_id, snapshot_on, stars, source),
        )
        seen += 1
        written += 1
    conn.commit()
    return seen, written


def category_rankings(
    conn: sqlite3.Connection,
    *,
    end_on: date,
    days: int = 7,
    limit_per_category: int = 10,
    min_growth: int = 1,
) -> dict[str, list[RankedProject]]:
    """Top projects per ranked category by stars gained in the window.

    Every slug in :data:`RANKED_CATEGORY_SLUGS` is present in the
    result, with an empty list when nothing qualifies -- a thin week
    must be visible as thin, not silently dropped from the chart.
    """
    if days < 1:
        raise ValueError("days must be >= 1")
    if limit_per_category < 1:
        raise ValueError("limit_per_category must be >= 1")
    baseline_cutoff = (end_on - timedelta(days=days)).isoformat()
    end_iso = end_on.isoformat()
    if conn.row_factory is None:
        conn.row_factory = sqlite3.Row

    rows = conn.execute(
        """
        SELECT
            c.slug AS category,
            p.full_name, p.html_url, p.description, p.language,
            cur.snapshot_on AS snapshot_on,
            cur.stars_total AS stars_total,
            base.snapshot_on AS baseline_on,
            base.stars_total AS baseline_stars
        FROM projects p
        JOIN categories c ON c.id = p.category_id
        JOIN star_snapshots cur ON cur.project_id = p.id
            AND cur.snapshot_on = (
                SELECT MAX(s.snapshot_on) FROM star_snapshots s
                WHERE s.project_id = p.id AND s.snapshot_on <= ?
            )
        LEFT JOIN star_snapshots base ON base.project_id = p.id
            AND base.snapshot_on = (
                SELECT MAX(s.snapshot_on) FROM star_snapshots s
                WHERE s.project_id = p.id AND s.snapshot_on <= ?
            )
        WHERE p.is_archived = 0
          AND c.slug != 'other'
          AND cur.snapshot_on > ?
        """,
        (end_iso, baseline_cutoff, baseline_cutoff),
    ).fetchall()

    by_category: dict[str, list[RankedProject]] = {
        slug: [] for slug in RANKED_CATEGORY_SLUGS
    }
    for row in rows:
        category = row["category"]
        if category not in by_category:
            continue  # unknown slug in DB: not a chart, never invent one
        stars_total = int(row["stars_total"])
        if row["baseline_stars"] is None:
            gained, basis = stars_total, "new_total_proxy"
            baseline_on, baseline_stars = None, None
        else:
            baseline_stars = int(row["baseline_stars"])
            gained, basis = stars_total - baseline_stars, "growth"
            baseline_on = row["baseline_on"]
        if gained < min_growth:
            continue
        by_category[category].append(
            RankedProject(
                rank=0,  # assigned after sorting
                category=category,
                full_name=row["full_name"],
                html_url=row["html_url"],
                description=row["description"] or "",
                language=row["language"] or "",
                stars_total=stars_total,
                stars_gained=gained,
                basis=basis,
                baseline_on=baseline_on,
                baseline_stars=baseline_stars,
                snapshot_on=row["snapshot_on"],
            )
        )

    for slug, entries in by_category.items():
        entries.sort(
            key=lambda e: (-e.stars_gained, -e.stars_total, e.full_name)
        )
        by_category[slug] = [
            replace(entry, rank=index + 1)
            for index, entry in enumerate(entries[:limit_per_category])
        ]
    return by_category


def render_markdown(
    rankings: Mapping[str, Sequence[RankedProject]],
    *,
    end_on: date,
    days: int = 7,
    category_names: Mapping[str, str] | None = None,
) -> str:
    """Render the charts as Markdown ready to paste into an issue draft.

    Proxy rows are marked † so the editor sees which numbers are
    measured growth and which are first-appearance totals before
    anything is published.
    """
    names = category_names or {}
    lines = [
        f"<!-- 分類榜草稿：截至 {end_on.isoformat()}，近 {days} 天星星成長，"
        "數據榜未實測；† 為無基準快照、以總星數為代理 -->",
        "",
    ]
    for slug in RANKED_CATEGORY_SLUGS:
        entries = rankings.get(slug, [])
        lines.append(f"### {names.get(slug, slug)}")
        lines.append("")
        if not entries:
            lines.append("（本週無符合條件的專案）")
            lines.append("")
            continue
        lines.append("| # | 專案 | 本週成長 | 總星數 | 語言 |")
        lines.append("|---|---|---|---|---|")
        for entry in entries:
            mark = " †" if entry.basis == "new_total_proxy" else ""
            lines.append(
                f"| {entry.rank} | [{entry.full_name}]({entry.html_url})"
                f" | +{entry.stars_gained:,}{mark}"
                f" | {entry.stars_total:,} | {entry.language or '-'} |"
            )
        lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="oss-weekly-zh 分類榜（本週星星成長）"
    )
    parser.add_argument("--end", help="統計截止日 YYYY-MM-DD（預設今天）")
    parser.add_argument("--days", type=int, default=7,
                        help="成長窗口天數（預設 7）")
    parser.add_argument("--limit", type=int, default=10,
                        help="每類最多幾名（預設 10）")
    parser.add_argument("--format", choices=("markdown", "json"),
                        default="markdown")
    parser.add_argument("--import-snapshot", metavar="PATH",
                        help="先匯入 data/snapshots/*.json 基準快照再排名")
    parser.add_argument("--database-url",
                        help="override OSS_WEEKLY_DATABASE_URL")
    args = parser.parse_args(argv)

    # Imported here so the ranking core stays usable (and testable)
    # without the FastAPI/config stack.
    from app.config import Settings
    from app.db import connect, init_db

    end_on = date.fromisoformat(args.end) if args.end else date.today()
    settings = Settings.from_env()
    conn = connect(args.database_url or settings.database_url)
    conn.row_factory = sqlite3.Row
    try:
        init_db(conn)
        if args.import_snapshot:
            payload = json.loads(
                Path(args.import_snapshot).read_text(encoding="utf-8")
            )
            seen, written = import_snapshot(conn, payload)
            print(f"imported snapshot: {seen} projects, "
                  f"{written} snapshot rows", file=sys.stderr)
        rankings = category_rankings(
            conn, end_on=end_on, days=args.days,
            limit_per_category=args.limit,
        )
        names = {
            row["slug"]: row["name_zh"]
            for row in conn.execute("SELECT slug, name_zh FROM categories")
        }
    finally:
        conn.close()

    if args.format == "json":
        print(json.dumps(
            {slug: [asdict(e) for e in entries]
             for slug, entries in rankings.items()},
            ensure_ascii=False, indent=2,
        ))
    else:
        print(render_markdown(
            rankings, end_on=end_on, days=args.days, category_names=names
        ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
