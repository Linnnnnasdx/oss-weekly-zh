# 開源精選週報 oss-weekly-zh

繁體中文開源精選週報：每週從 GitHub 熱門專案精選 10 個，用繁中說明這是什麼、適合誰、值不值得試，避開炒作與刷星專案。排行榜以 RWD 網站呈現，附歷史存檔與分類篩選。

A Traditional Chinese weekly digest of open source projects: 10 hand-picked trending GitHub repos each week, explained in zh-TW — what it is, who it's for, and whether it's worth trying. Presented as a responsive website with archives and category filters.

## 網站

**https://linnnnnasdx.github.io/oss-weekly-zh/**（[歷史存檔頁](https://linnnnnasdx.github.io/oss-weekly-zh/archive.html)）

## 最新一期：第 0 期（試刊號）2026-12-14 ～ 12-20

| # | 專案 | 分類 | 一句話 |
|---|------|------|--------|
| 1 | [Ray-lea/Argus](https://github.com/Ray-lea/Argus) | 開發工具 | Rust 寫的 Windows 工作管理員，快又輕 |
| 2 | [ClickHouse/ClickStack](https://github.com/ClickHouse/ClickStack) | 後端 | 開源可觀測性平台，統一 logs、metrics、traces |
| 3 | [LewisOrton/tailremote](https://github.com/LewisOrton/tailremote) | 開發工具 | 0.5 MB 的遠端桌面 |
| 4 | [gelenmedya/rustyfiles](https://github.com/gelenmedya/rustyfiles) | 開發工具 | Rust 檔案管理員，雙窗格快速預覽 |
| 5 | [jonathanmuller/NoModem](https://github.com/jonathanmuller/NoModem) | 其他 | ESP32-S3 軟體定義 LTE |
| 6 | [gary23w/f-ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers) | 資安 | 自動向資料仲介要求刪除個資 |
| 7 | [shanraisshan/claude-code-best-practice](https://github.com/shanraisshan/claude-code-best-practice) | AI | Claude Code 實戰指南 |
| 8 | [debpalash/VoiceStudio](https://github.com/debpalash/VoiceStudio) | AI | 本地語音克隆與配音工作室 |
| 9 | [magnitudedev/magnitude](https://github.com/magnitudedev/magnitude) | AI | 本機大模型推論引擎 |
| 10 | [mksglu/context-mode](https://github.com/mksglu/context-mode) | AI | 幫 coding agent 省 context |

完整介紹（這是什麼、適合誰、值不值得試）見 [weekly/2026-W51.md](weekly/2026-W51.md) 或網站。

## 篩選原則

- 排除刷星嫌疑、純清單型 repo、無 README、話題型非工具專案。
- 同類專案再熱門，也只留最能回答「適合誰」的。
- 每個入選專案必須能回答「這是什麼、適合誰、值不值得試」。

## 歷史存檔與深度分析

- [歷史存檔頁](https://linnnnnasdx.github.io/oss-weekly-zh/archive.html) — 歷期排行榜與深度分析索引
- [第 0 期（試刊號）2026-W51](weekly/2026-W51.md) — 2026-12-14 ～ 12-20
- [專案深度分析 #1：ClickHouse/ClickStack](analyses/2026-12-24-clickstack.md) — 2026-12-24（讀文件與 repo 資料，未實測）
- 第 1 期（正式版）預定 2026-12-28 發布，[候選清單](candidates/2026-W53.md)已於 2026-12-27 預備

## 技術架構

前後端分離：Python 3.12 + FastAPI 後端、Vue 3 + Vite 前端、SQLite 資料庫、RWD 網站。分階段導入中，目前上線為靜態版；後端已完成 FastAPI 骨架、SQLite schema 與 GitHub API 候選抓取腳本，前端框架版尚未建立。

## 結構

- `weekly/` — 每期排行榜存檔（Markdown）
- `candidates/` — 每週日預備的下期候選清單（篩選過程與備選名單）
- `analyses/` — 專案深度分析
- `docs/` — 網站（GitHub Pages 上線版，含首頁、歷史存檔頁、robots.txt、sitemap.xml）
- `site/` — 網站靜態版原始檔（與 `docs/` 同步維護，改網站時兩份都要更新）
- `backend/` — FastAPI 後端與抓取腳本（建置中）
- `CHANGELOG.md` — 每日更新紀錄

## 授權

程式碼 MIT，內容 CC BY 4.0。
