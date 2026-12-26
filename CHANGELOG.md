# 更新紀錄

本專案每日一筆有實質內容的更新；每週一發布新一期排行榜。以下依日期倒序記錄。

## 2026-12-26（週六）— 網站改進與文件補齊

- 新增歷史存檔頁 `archive.html`（歷期排行榜與深度分析索引），首頁加入導覽列與存檔區塊；`site/` 與 `docs/` 同步。
- SEO 基本設定：meta description／keywords、canonical、Open Graph、Twitter Card、JSON-LD、theme-color，並新增 `robots.txt` 與 `sitemap.xml`。
- 文件補齊：README 新增歷史存檔與深度分析索引、更新技術架構進度與目錄結構說明；新增本更新紀錄。

## 2026-12-25（週五）— GitHub API 抓取腳本

- `backend/app/fetch.py` 以 GitHub Search API 抓熱門專案候選清單並存入 SQLite `projects` 表（upsert 保留既有分類）。
- 新增 `tests/test_fetch.py`，pytest 15 passed；dry-run 實測抓到近 7 天候選並寫入暫存資料庫。

## 2026-12-24（週四）— 專案深度分析第 1 篇

- [ClickHouse/ClickStack](analyses/2026-12-24-clickstack.md)：標明讀文件與 repo 資料、未實測；修正試刊號「專案很新」的說法（repo 2023 年建立，前身 HyperDX）。

## 2026-12-23（週三）— 資料庫 schema

- SQLite schema：`categories`／`issues`／`projects` 三張核心表，加 `issue_projects` 關聯表保存每期排名與星數快照；pytest 9 passed。

## 2026-12-22（週二）— 後端 FastAPI 骨架

- Python 3.12 + FastAPI 專案結構、健康檢查 API 與 requirements，附通過的測試。

## 2026-12-21（週一）— 專案啟動

- 建立 repo、README、第 0 期試刊號（[weekly/2026-W51.md](weekly/2026-W51.md)），RWD 靜態網站上線 GitHub Pages。
