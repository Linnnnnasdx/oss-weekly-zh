# 更新紀錄

本專案每日一筆有實質內容的更新；每週一發布新一期排行榜。以下依日期倒序記錄。

## 2027-01-02（週六）— 網站新增「排名方法」頁

- 新增 `site/methodology.html`（`docs/` 同步）：把主榜編輯精選與分類數據榜的差別寫成對照表，並公開分類榜「本週成長」的快照計算方式（基準日逐列標明、無基準新專案以 † 標記總星數代理、封存／過期資料不入榜）、排除與異常跳升處理、勘誤規則（歷史名次與星數不回改、查無 repo 加註）與方法限制（星數衡量被看見而非品質、候選池涵蓋範圍、自動分類邊界）。
- 明確註明第一期分類榜為代理指標例外，2027-01-04 第 2 期起改用真實成長排名，第一期名次不回頭重算。
- 首頁、分類榜、歷史存檔三頁導覽（`site/`／`docs/` 同步）加入「排名方法」連結；sitemap 與 README 同步。

## 2027-01-01（週五）— 分類榜期中成長追蹤與勘誤

- [weekly/categories/2026-W53-growth-check-2027-01-01.md](weekly/categories/2026-W53-growth-check-2027-01-01.md)：週五分類資料更新。第一期分類榜 110 個入榜專案逐一重查星數（GitHub Search API，2027-01-01），與 2026-12-28 基準對照：108 個查到、4 天合計 +21,088 星，成長前四為 fursonek/smooth +5,001、everettjf/PocketNT +2,982、context-dot-dev/blood-browser +2,434、yetone/alma +1,281；並記錄 Blood 生態系跨類同步衝高、資安／DevOps／後端成長薄等下期編輯注意事項。
- 勘誤：資安第 2 名 owencherry/NemesIIS-Shield 與 DevOps 第 6 名 XiNian-dada/magpie-pirten-continuation 查無（可能已刪除、轉私有或改名，未推測原因），已在分類榜原文文末加註，下期若仍查無將排除並註明；資料類 sunilding1999/sql-compare-15-pro 9→162 星（+1,700%）標記為異常跳升待查，發布前需查證星數來源。
- README 與分類榜網站頁（`site/`／`docs/` 同步）加入期中追蹤連結；歷史榜單名次與星數不回改。

## 2026-12-31（週四）— 專案深度分析第 3 篇

- [yetone/alma](analyses/2026-12-31-alma.md)：第 1 期第 2 名的深度分析。星星數 2026-12-31 查閱為 8,288（12-28 快照 6,991，三天 +1,297）、open issues 1,265；標明讀 README、AGENTS.md、SECURITY.md 與 repo／issue／commit 資料，未實測。
- 結論由「值得關注」升級為「值得試（謹慎）」：版號（桌面 0.4.3220、Android 11.40）與 800 多篇 postmortem 顯示它是成熟產品而非一週原型，但信任面大、後端正處 Node→Go 過渡、維護集中一人，建議先在非關鍵專案試。
- README 與歷史存檔頁（`site/`／`docs/` 同步）加入分析 #3 索引。

## 2026-12-30（週三）— 分類榜本週成長排名引擎

- 新增 `backend/app/rankings.py`：由 `star_snapshots` 計算 11 類分類榜的本週星星成長 Top 10，為下週一第二期分類榜從「新建專案總星數代理」切換到真實成長排名做準備。基準取窗口起點（含）之前最新快照並逐列標明日期；無基準的新專案以總星數為代理、標記 `new_total_proxy`（Markdown 輸出以 † 標示）；封存專案、「其他」標籤與窗口內無新快照的過期資料不入榜；同分依總星數、專案名決定順序，確保重跑結果一致。
- 快照匯入：`data/snapshots/*.json` 可匯回新資料庫重建基準（冪等、不覆寫人工分類）；以真實基準檔 `data/snapshots/2026-12-28.json` 實測匯入 1,247 筆並重跑驗證不重複，僅有基準、窗口內無新快照時各類榜正確為空（不產生假成長）。
- 新增 `backend/tests/test_rankings.py`（成長排序、代理標記、過期／封存／其他排除、基準缺日、快照匯入冪等、Markdown 標記）；後端 README 同步新增排名模組說明與使用方式。

## 2026-12-29（週二）— 網站回上一版（分類榜分頁呈現）

- 使用者決定回上一版：撤銷同日稍早「最新一期頁直接展開 11 類」改版，首頁回到主榜精選 Top 10、分類榜在 `categories.html` 分頁呈現（保留分類榜入口標示）；11 類分類榜資料本身保留不變。

## 2026-12-29（週二）— 最新一期頁直接展開 11 類

- 使用者選擇最新一期頁直接展開 11 類：首頁（`site/`／`docs/` 同步）主榜精選 Top 10 之後同頁展開 11 個分類榜（每類 Top 10，資料與星數與 2026-W53 分類榜一致，未重新抓取），附分類快速跳轉錨點，預設全部展開；分類區註明數據榜未實測與代理指標。
- `categories.html` 保留為直達頁；導覽、歷史存檔頁與 README 入口文字同步改為新結構。

## 2026-12-29（週二）— 專案深度分析第 2 篇

- [fursonek/smooth](analyses/2026-12-29-smooth.md)：第 1 期第 1 名的深度分析。星星數 2026-12-29 查閱為 10,742（12-28 快照 8,887，單日 +1,855）、open issues 1,103；標明讀 README、CHANGELOG 與 repo／issue 資料，未實測（執行環境無 Windows 11）。
- 結論維持「值得試（謹慎）」：風險控制與隱私交代完整，但官方明說輸入法未測，繁中使用者應先用 `--try` 並把輸入法列為第一驗證項。
- README 與歷史存檔頁（`site/`／`docs/` 同步）加入分析 #2 索引。

## 2026-12-28（週一）— 分類擴充與第一期分類榜

- 新增 5 個分類：桌面與生產力、行動裝置、遊戲、DevOps 與基礎設施、自架服務。連同原有 AI、開發工具、前端、後端、資料、資安，共 11 個分類榜；「其他」只作標籤不做榜。
- 第一期分類榜 [weekly/categories/2026-W53.md](weekly/categories/2026-W53.md)：每類 Top 10 數據榜（未實測）。本期尚無上週基準，以 2026-12-21 ～ 12-27 新建專案總星數排序（2026-12-28 快照）；下期起改本週成長。排除三個模板化仿冒 repo 群與作弊／行銷 repo，理由寫在文中。
- 星數基準快照 [data/snapshots/2026-12-28.json](data/snapshots/2026-12-28.json)：入榜 110 個加候選池共 1,247 個專案。
- 後端：分類種子擴充至 12 個（含其他）、schema 新增 `star_snapshots` 每日快照表、`fetch.py` 新增 topic + 關鍵字自動分類並在抓取時記錄快照；pytest 18 passed。
- 網站新增分類榜頁 `categories.html`（分類篩選、RWD），首頁與歷史存檔頁導覽加入分類榜連結，sitemap 同步；`site/` 與 `docs/` 兩份同步。

## 2026-12-28（週一）— 第 1 期正式排行榜發布

- 新增 [weekly/2026-W53.md](weekly/2026-W53.md)：涵蓋 2026-12-21 ～ 12-27，精選 10 個專案，星星數字更新為 2026-12-28 總星數快照（GitHub Search API）。
- 「本週值得試」實測 taehnkim/webxtract 0.0.7：繁中新聞 HTML 萃取正確、雜訊全清、Node bundle gzip 99,033 bytes 符合宣稱；其餘專案標明讀 README 與 repo 資料、未實測。
- 上週遺珠（freefall／rattle／humanoit）查證仍在成長，但屬上一期期間且題材重複，決定不替換並在文中說明。
- 網站首頁換上第 1 期、歷史存檔頁與 README 同步更新（`site/` 與 `docs/` 兩份），sitemap lastmod 更新。

## 2026-12-27（週日）— 第 1 期候選清單預備

- 新增 [candidates/2026-W53.md](candidates/2026-W53.md)：以 GitHub Search API 抓取近 7 天新建熱門專案，經篩選原則過濾後提出建議入選 Top 10、9 個備選與 3 個上週遺珠（發布前查證本週成長），並記錄本週刻意不選的專案與理由（破甲提示詞、SEO 導流 repo、模板化疑似仿冒 repo 群等）。
- 星星數字為 2026-12-27 總星數快照，正式發布（12-28）前再更新；判斷皆為讀 README 與 repo 資料，未實測。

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
