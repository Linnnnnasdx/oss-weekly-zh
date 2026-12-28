-- oss-weekly-zh SQLite schema (2026-12-23)
--
-- Core tables: categories (分類), issues (期數), projects (專案),
-- star_snapshots (每日星數快照，供分類榜計算本週成長).
-- issue_projects links a project into a specific issue, because the same
-- project can appear in several weeks and each appearance has its own
-- rank, star snapshot and editorial judgement. Keeping those fields on
-- the link row preserves history instead of overwriting it every week.
--
-- Conventions:
--   * Timestamps are ISO-8601 text in UTC (SQLite has no datetime type).
--   * Dates (period_start / period_end) are ISO dates: YYYY-MM-DD.
--   * Star counts are snapshots; the source and fetch time are stored
--     alongside them so published numbers stay auditable.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY,
    slug        TEXT NOT NULL UNIQUE,
    name_zh     TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS issues (
    id           INTEGER PRIMARY KEY,
    issue_number INTEGER NOT NULL UNIQUE CHECK (issue_number >= 0),
    year         INTEGER NOT NULL CHECK (year BETWEEN 2020 AND 2100),
    week         INTEGER NOT NULL CHECK (week BETWEEN 1 AND 53),
    -- e.g. '2026-W51'; matches the weekly/YYYY-Www.md archive filename.
    slug         TEXT NOT NULL UNIQUE,
    title        TEXT NOT NULL DEFAULT '',
    summary      TEXT NOT NULL DEFAULT '',
    period_start TEXT NOT NULL,
    period_end   TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'draft'
                 CHECK (status IN ('draft', 'published')),
    -- Where this issue's star numbers came from (source + retrieval date).
    source_note  TEXT NOT NULL DEFAULT '',
    published_at TEXT,
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (year, week),
    CHECK (period_end >= period_start),
    CHECK (status = 'draft' OR published_at IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS projects (
    id                INTEGER PRIMARY KEY,
    -- GitHub's numeric repo id; stable across renames. Nullable because
    -- manually curated entries may be added before the fetch script runs.
    github_id         INTEGER UNIQUE,
    owner             TEXT NOT NULL,
    name              TEXT NOT NULL,
    full_name         TEXT NOT NULL UNIQUE,  -- 'owner/name'
    html_url          TEXT NOT NULL,
    description       TEXT NOT NULL DEFAULT '',
    homepage          TEXT NOT NULL DEFAULT '',
    language          TEXT NOT NULL DEFAULT '',
    license_spdx      TEXT NOT NULL DEFAULT '',
    -- JSON array of GitHub topics, e.g. '["cli", "rust"]'.
    topics            TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(topics)),
    stars_total       INTEGER NOT NULL DEFAULT 0 CHECK (stars_total >= 0),
    forks_count       INTEGER NOT NULL DEFAULT 0 CHECK (forks_count >= 0),
    open_issues_count INTEGER NOT NULL DEFAULT 0 CHECK (open_issues_count >= 0),
    is_archived       INTEGER NOT NULL DEFAULT 0 CHECK (is_archived IN (0, 1)),
    category_id       INTEGER REFERENCES categories (id) ON DELETE SET NULL,
    pushed_at         TEXT,  -- last push on GitHub, as reported by the API
    fetched_at        TEXT,  -- when we last refreshed this row from the API
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    CHECK (full_name = owner || '/' || name)
);

CREATE TABLE IF NOT EXISTS issue_projects (
    id                INTEGER PRIMARY KEY,
    issue_id          INTEGER NOT NULL REFERENCES issues (id) ON DELETE CASCADE,
    project_id        INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,
    rank              INTEGER NOT NULL CHECK (rank BETWEEN 1 AND 10),
    -- Star snapshot for this issue; projects.stars_total keeps moving,
    -- so the numbers as published are frozen here.
    stars_at_issue    INTEGER CHECK (stars_at_issue IS NULL OR stars_at_issue >= 0),
    stars_gained_week INTEGER,
    -- Editorial fields (繁中精選判斷), written per appearance.
    title_zh          TEXT NOT NULL DEFAULT '',
    summary_zh        TEXT NOT NULL DEFAULT '',  -- 這是什麼
    audience_zh       TEXT NOT NULL DEFAULT '',  -- 適合誰
    verdict_zh        TEXT NOT NULL DEFAULT '',  -- 值不值得試
    notes_zh          TEXT NOT NULL DEFAULT '',  -- 注意事項（授權、平台、部署門檻）
    verification      TEXT NOT NULL DEFAULT '文件查閱'
                      CHECK (verification IN ('實測', '讀碼與文件', '文件查閱')),
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (issue_id, project_id),
    UNIQUE (issue_id, rank)
);

-- Daily star snapshots: one row per project per day. Category rankings
-- rank by weekly growth (today minus 7 days ago), which is only
-- computable if snapshots accumulate before they are needed. The same
-- data is exported weekly to data/snapshots/YYYY-MM-DD.json in the repo
-- so the baseline survives outside any single database.
CREATE TABLE IF NOT EXISTS star_snapshots (
    id          INTEGER PRIMARY KEY,
    project_id  INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,
    snapshot_on TEXT NOT NULL,  -- ISO date YYYY-MM-DD
    stars_total INTEGER NOT NULL CHECK (stars_total >= 0),
    source      TEXT NOT NULL DEFAULT 'github-search-api',
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (project_id, snapshot_on)
);

CREATE INDEX IF NOT EXISTS idx_star_snapshots_date
    ON star_snapshots (snapshot_on);
CREATE INDEX IF NOT EXISTS idx_star_snapshots_project_date
    ON star_snapshots (project_id, snapshot_on);

CREATE INDEX IF NOT EXISTS idx_projects_category
    ON projects (category_id);
CREATE INDEX IF NOT EXISTS idx_projects_stars
    ON projects (stars_total DESC);
CREATE INDEX IF NOT EXISTS idx_issue_projects_project
    ON issue_projects (project_id);
CREATE INDEX IF NOT EXISTS idx_issues_status_published
    ON issues (status, published_at DESC);

-- Keep updated_at honest without relying on every writer remembering.
CREATE TRIGGER IF NOT EXISTS trg_categories_updated_at
AFTER UPDATE ON categories
FOR EACH ROW
BEGIN
    UPDATE categories
       SET updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
     WHERE id = OLD.id;
END;

CREATE TRIGGER IF NOT EXISTS trg_issues_updated_at
AFTER UPDATE ON issues
FOR EACH ROW
BEGIN
    UPDATE issues
       SET updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
     WHERE id = OLD.id;
END;

CREATE TRIGGER IF NOT EXISTS trg_projects_updated_at
AFTER UPDATE ON projects
FOR EACH ROW
BEGIN
    UPDATE projects
       SET updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
     WHERE id = OLD.id;
END;

CREATE TRIGGER IF NOT EXISTS trg_issue_projects_updated_at
AFTER UPDATE ON issue_projects
FOR EACH ROW
BEGIN
    UPDATE issue_projects
       SET updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
     WHERE id = OLD.id;
END;
