# 開源精選週報 oss-weekly-zh

繁體中文開源精選週報：每週從 GitHub 熱門專案精選 10 個，用繁中說明這是什麼、適合誰、值不值得試，避開炒作與刷星專案。排行榜以 RWD 網站呈現，附歷史存檔與分類篩選。

A Traditional Chinese weekly digest of open source projects: 10 hand-picked trending GitHub repos each week, explained in zh-TW — what it is, who it's for, and whether it's worth trying. Presented as a responsive website with archives and category filters.

## 網站

**https://linnnnnasdx.github.io/oss-weekly-zh/**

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

## 技術架構

前後端分離：Python 3.12 + FastAPI 後端、Vue 3 + Vite 前端、SQLite 資料庫、RWD 網站。分階段導入中，目前上線為靜態版。

## 結構

- `weekly/` — 每期排行榜存檔（Markdown）
- `docs/` — 網站（GitHub Pages）
- `backend/` — FastAPI 後端（建置中）
- `frontend/` — Vue 3 前端（建置中）

## 授權

程式碼 MIT，內容 CC BY 4.0。
