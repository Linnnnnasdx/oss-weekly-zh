# 開源精選週報 oss-weekly-zh

繁體中文開源精選週報：每週從 GitHub 熱門專案精選 10 個，用繁中說明這是什麼、適合誰、值不值得試，避開炒作與刷星專案。排行榜以 RWD 網站呈現，附歷史存檔與分類篩選；另有 11 個分類的每週 Top 10 數據榜。

A Traditional Chinese weekly digest of open source projects: 10 hand-picked trending GitHub repos each week, explained in zh-TW — what it is, who it's for, and whether it's worth trying. Presented as a responsive website with archives and category filters.

## 網站

**[https://linnnnnasdx.github.io/oss-weekly-zh/](https://linnnnnasdx.github.io/oss-weekly-zh/)**（[分類榜](https://linnnnnasdx.github.io/oss-weekly-zh/categories.html)・[歷史存檔頁](https://linnnnnasdx.github.io/oss-weekly-zh/archive.html)・[排名方法](https://linnnnnasdx.github.io/oss-weekly-zh/methodology.html)）

## 最新一期：第 1 期 2026-12-21 ～ 12-27（2026-12-28 發布）

| # | 專案 | 分類 | 一句話 |
|---|------|------|------|
| 1 | [fursonek/smooth](https://github.com/fursonek/smooth) | 開發工具 | Rust 寫的 Windows 11 shell |
| 2 | [yetone/alma](https://github.com/yetone/alma) | AI | AI agent harness 與 GUI 用戶端 |
| 3 | [anomalyco/bloodshot](https://github.com/anomalyco/bloodshot) | 其他 | 用寫程式的方式做電影 |
| 4 | [context-dot-dev/blood-browser](https://github.com/context-dot-dev/blood-browser) | 開發工具 | 從零寫的 headless browser |
| 5 | [cihataykas/talktofit-3d-exercises](https://github.com/cihataykas/talktofit-3d-exercises) | 其他 | 680 個動作的 3D 健身圖庫 |
| 6 | [everettjf/PocketNT](https://github.com/everettjf/PocketNT) | 其他 | 在 Android 上原生跑 Windows ARM64 程式 |
| 7 | [whstudio123/ChipCell](https://github.com/whstudio123/ChipCell) | 其他 | 單晶片 LTE 基地台 |
| 8 | [Sujalx77/Rustyrar](https://github.com/Sujalx77/Rustyrar) | 開發工具 | Rust 壓縮檔管理員 |
| 9 | [taehnkim/webxtract](https://github.com/taehnkim/webxtract) | 資料 | 99 KB 的 HTML 內容萃取器（本週值得試，已實測） |
| 10 | [erfanzar/inferrax](https://github.com/erfanzar/inferrax) | AI | Apple Silicon 原生推論引擎 |

完整介紹（這是什麼、適合誰、值不值得試）見 [weekly/2026-W53.md](weekly/2026-W53.md) 或網站。

## 分類排行榜

主榜之外，11 個分類（AI、開發工具、前端、後端、資料、資安、桌面與生產力、行動裝置、遊戲、DevOps 與基礎設施、自架服務）每週各一份 Top 10 數據榜，一句話繁中介紹，未實測；「其他」只作標籤不做榜。週一與主榜一起發布。

- [分類榜網站頁](https://linnnnnasdx.github.io/oss-weekly-zh/categories.html)
- [2026-W53 分類榜原文](weekly/categories/2026-W53.md) — 本期尚無上週基準，以期間內新建專案總星數排序（2026-12-28 快照）；下期起改本週星星成長，基準快照在 [data/snapshots/](data/snapshots/)
- [分類榜期中成長追蹤（2027-01-01）](weekly/categories/2026-W53-growth-check-2027-01-01.md) — 110 個入榜專案重查星數與 2026-12-28 基準對照，含查無 repo 勘誤與異常跳升待查標記

## 篩選原則

完整規則見網站的[排名方法頁](https://linnnnnasdx.github.io/oss-weekly-zh/methodology.html)：主榜編輯精選與分類數據榜的差別、本週成長的快照計算與 † 代理指標、排除與勘誤規則。

- 排除刷星嫌疑、純清單型 repo、無 README、話題型非工具專案。
- 同類專案再熱門，也只留最能回答「適合誰」的。
- 每個入選專案必須能回答「這是什麼、適合誰、值不值得試」。

## 歷史存檔與深度分析

- [歷史存檔頁](https://linnnnnasdx.github.io/oss-weekly-zh/archive.html) — 歷期排行榜與深度分析索引
- [分類榜 2026-W53](weekly/categories/2026-W53.md) — 11 類 × Top 10 數據榜
- [第 1 期 2026-W53](weekly/2026-W53.md) — 2026-12-21 ～ 12-27（[候選清單](candidates/2026-W53.md)）
- [專案深度分析 #3：yetone/alma](analyses/2026-12-31-alma.md) — 2026-12-31（讀文件與 repo 資料，未實測）
- [專案深度分析 #2：fursonek/smooth](analyses/2026-12-29-smooth.md) — 2026-12-29（讀文件與 repo 資料，未實測）
- [專案深度分析 #1：ClickHouse/ClickStack](analyses/2026-12-24-clickstack.md) — 2026-12-24（讀文件與 repo 資料，未實測）
- [第 0 期（試刊號）2026-W51](weekly/2026-W51.md) — 2026-12-14 ～ 12-20

## 技術架構

前後端分離：Python 3.12 + FastAPI 後端、Vue 3 + Vite 前端、SQLite 資料庫、RWD 網站。分階段導入中，目前上線為靜態版；後端已完成 FastAPI 骨架、SQLite schema（含每日星數快照表）、GitHub API 候選抓取與自動分類腳本，前端框架版尚未建立。

## 結構

- `weekly/` — 每期排行榜存檔（Markdown）；`weekly/categories/` 為分類榜
- `data/snapshots/` — 每週星數基準快照（JSON，供下週計算成長）
- `candidates/` — 每週日預備的下期候選清單（篩選過程與備選名單）
- `analyses/` — 專案深度分析
- `docs/` — 網站（GitHub Pages 上線版，含首頁、歷史存檔頁、robots.txt、sitemap.xml）
- `site/` — 網站靜態版原始檔（與 `docs/` 同步維護，改網站時兩份都要更新）
- `backend/` — FastAPI 後端與抓取腳本（建置中）
- `CHANGELOG.md` — 每日更新紀錄

## 授權

程式碼 MIT，內容 CC BY 4.0。
