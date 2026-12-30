# oss-weekly-zh 後端

Python 3.12 + FastAPI。負責抓 GitHub API、篩選分類、保存歷史數據，
並提供排行榜、分類、搜尋與歷史期數 API 給前端（Vue 3 + Vite）使用。

目前階段：**骨架 + 資料庫 schema + 候選抓取／自動分類 + 分類榜成長排名**
（2026-12-30）。已有根目錄與健康檢查 endpoint、SQLite 資料庫 schema
（分類、期數、專案）、GitHub API 抓取腳本（熱門候選清單存進資料庫），
以及由星數快照計算 11 類分類榜本週成長的排名模組；排行榜 API 在後續
步驟加入。期間網站由 `docs/` 的靜態版維持上線，
不中斷。

## 結構

```text
backend/
├── app/
│   ├── __init__.py   # 套件版本
│   ├── config.py     # 環境變數設定（Settings）
│   ├── db.py         # SQLite 連線、初始化、分類種子資料
│   ├── schema.sql    # 資料庫 schema（分類／期數／專案／期數-專案關聯）
│   ├── fetch.py      # GitHub API 候選抓取（存進 projects 表）
│   ├── rankings.py   # 分類榜本週成長排名（讀 star_snapshots）
│   └── main.py       # FastAPI app factory、/ 與健康檢查、啟動時建表
├── tests/
│   ├── test_health.py
│   ├── test_db.py
│   ├── test_fetch.py
│   └── test_rankings.py
├── requirements.txt
└── requirements-dev.txt
```

## 資料庫（SQLite）

核心三張表，另加一張關聯表保存每期入選紀錄：

| 表 | 用途 |
|---|---|
| `categories` | 分類（AI、開發工具、前端、後端、資料、資安、桌面與生產力、行動裝置、遊戲、DevOps 與基礎設施、自架服務、其他），啟動時自動種子；前 11 個做分類榜，「其他」只作標籤 |
| `issues` | 期數（期號、年/週、期間、草稿/已發布、星數來源註記） |
| `projects` | 專案（GitHub 資訊、星數、語言、授權、分類） |
| `issue_projects` | 某專案在某期的排名、當期星數快照與繁中判斷（這是什麼／適合誰／值不值得試／驗證方式） |
| `star_snapshots` | 每日星數快照（一專案一天一筆），分類榜以本週成長排名的基準；每週另匯出 JSON 到 repo 的 `data/snapshots/` |

同一專案可以跨期再次入選，每期的排名與星數各自保留，不會被新一期覆寫。

初始化（冪等，伺服器啟動時也會自動執行）：

```bash
cd backend
python -m app.db --check   # 建表 + 種子分類，並印出各表筆數
```

## 抓取熱門候選（GitHub API）

GitHub 沒有官方 trending API，腳本用 Search API 近似：建立時間在
最近 N 天內、星數達門檻、非封存非 fork，依星數排序。這是給編輯
篩選的候選池，不是排行榜本身；入選仍要過篩選原則（排除刷星嫌疑、
要有 README、近期有維護、答得出適合誰與值不值得試）。只用標準
函式庫，不需額外依賴。重跑會更新既有專案的星數等欄位，但不會
覆寫已分類的 `category_id`；未分類者以 topic + 名稱／描述關鍵字自動分類（`classify_candidate`），每次抓取同時記錄當日星數快照。

```bash
cd backend
python -m app.fetch                    # 近 7 天、>=50 星、最多 50 筆
python -m app.fetch --days 30 --limit 30
python -m app.fetch --language Python --topic cli
python -m app.fetch --dry-run          # 只印出，不寫資料庫
```

未登入的 Search API 限流為每分鐘 10 次；設定環境變數
`GITHUB_TOKEN` 可提高到每分鐘 30 次（token 只從環境讀取，不存入
資料庫、不印出）。

## 分類榜：本週成長排名

11 個分類榜依近 7 天星星成長排序（不是總星數，避免同一批知名專案
每週霸榜）。`app/rankings.py` 從 `star_snapshots` 計算：目前值是窗口內
最新快照，基準是窗口起點（含）之前最新快照，基準日期逐列標明；沒有
基準的新專案以總星數為代理並標記 `new_total_proxy`（Markdown 輸出以
† 標示），編輯發布前可逐一查證。封存專案與「其他」標籤不入榜，窗口內
無新快照的專案視為資料過期、不排名。

每週匯出的 `data/snapshots/YYYY-MM-DD.json` 可匯回任何新資料庫重建基準
（冪等，不覆寫已人工分類的專案），下週一發布前先匯入上週基準再排名：

```bash
cd backend
python -m app.rankings --import-snapshot ../data/snapshots/2026-12-28.json --end 2027-01-04
python -m app.rankings --end 2027-01-04 --format json   # 機器可讀版
```

## 本地執行

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

啟動後：

- `GET /` — 服務資訊
- `GET /health`、`GET /api/v1/health` — 健康檢查（status / version / environment / timestamp）
- `GET /docs` — OpenAPI 文件（FastAPI 自動產生）

## 設定（環境變數）

| 變數 | 預設 | 說明 |
|---|---|---|
| `OSS_WEEKLY_APP_NAME` | `oss-weekly-zh` | 服務名稱 |
| `OSS_WEEKLY_ENV` | `development` | 執行環境標籤 |
| `OSS_WEEKLY_DATABASE_URL` | `sqlite:///./oss_weekly.db` | SQLite 資料庫位置 |
| `GITHUB_TOKEN` | （無） | 選填，提高抓取腳本的 GitHub API 限流額度 |

## 測試

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```
