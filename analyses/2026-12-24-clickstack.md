# 專案深度分析 #1：ClickHouse/ClickStack

> 日期：2026-12-24
> 來源期數：第 0 期試刊號（2026-W51）第 2 名
> 驗證方式：**讀碼與文件**（官方 README、LICENSE 與 GitHub repo 資料），**尚未實測部署**
> 星星數：10,173（GitHub 搜尋資料，2026-12-24 查閱）；forks 547、open issues 283
> Repo：https://github.com/ClickHouse/ClickStack

## 一句話結論

ClickStack 值得後端／SRE 團隊排進試用清單，但它不是「裝起來就取代 Datadog」的捷徑：真正的成本不在授權費，而在自架 ClickHouse、資料保留、告警與權限治理的維運責任。已經在用 ClickHouse 或 OpenTelemetry 的團隊，試用門檻最低；沒有這兩者基礎的團隊，應先用一週做小規模驗證，不要直接遷移正式環境。

## 這是什麼

ClickStack（前身為 HyperDX）是由 ClickHouse 官方維護的開源可觀測性平台，把 logs、metrics、traces、errors 與 session replay 放在同一個介面查詢，底層使用 ClickHouse，資料接入以 OpenTelemetry 為主。官方 README 用「Kibana, for ClickHouse」來形容它：重點不是再造一個資料庫，而是讓工程師能在 ClickHouse 上快速搜尋與視覺化遙測資料。

主要能力（依官方 README）：

- 在同一處關聯查詢 logs、metrics、session replay 與 traces
- schema-agnostic，可接既有 ClickHouse schema
- 全文與屬性搜尋（例如 `level:err`），SQL 為可選
- 事件異常趨勢分析（event deltas）
- 告警設定、儀表板、live tail
- 原生 JSON 字串查詢
- OpenTelemetry 開箱支援，也提供 Browser、Node.js、Python 等 SDK

## 為什麼現在值得看

1. **維護者與底層一致**：repo 在 ClickHouse 官方組織下，2023-09-13 建立，2026-12-23 仍有 commit；不是一次性熱門專案。試刊號引用的是第三方週榜數字，本篇改以 GitHub repo 資料為準。
2. **接入標準不綁死**：OpenTelemetry 是 CNCF 的廠商中立標準。就算之後換平台，埋點不至於全部重寫，這降低了試用風險。
3. **試用路徑清楚**：官方提供 all-in-one Docker image，一個指令就能起 ClickHouse、ClickStack UI、OpenTelemetry Collector 與 MongoDB：

```bash
docker run -p 8080:8080 -p 4317:4317 -p 4318:4318 docker.clickhouse.com/clickhouse/clickstack-all-in-one
```

官方建議測試環境至少 4 GB RAM、2 cores。防火牆環境需注意 UI、API 與 OTel collector 的 port（README 提到 8080、8000、4318）。

## 適合誰

| 情境 | 適合程度 | 理由 |
|---|---|---|
| 已用 ClickHouse 存 logs／事件資料 | 高 | 可直接在既有資料上加查詢層，不必先遷移 |
| 已導入 OpenTelemetry、正在評估自架監控 | 高 | 接入路徑最短，試用成本低 |
| 覺得商業 APM 帳單隨資料量失控的中型團隊 | 中高 | 自架可控成本，但要自己扛維運 |
| 只有少數服務、沒有專職 SRE 的小團隊 | 中低 | 省下授權費，卻多一個要維運的系統 |
| 需要成熟權限、稽核、SLA 的企業環境 | 先驗證 | 這些需求不能只看 README，必須實測與查文件 |

## 值不值得試：判斷與代價

**值得試，但用「驗證清單」試，不要用感覺試。**

優點是定位清楚、標準開放、官方維護、MIT 授權。代價也很具體：

- **維運責任轉移到自己身上**：ClickHouse 的容量、備份、升級、資料保留（retention）與查詢成本，都變成團隊自己的工作。
- **告警品質要實測**：README 說告警「幾次點擊」可設定，但告警是否穩定、通知管道是否符合團隊流程，要在試用期驗證。
- **open issues 283**：不代表品質差（活躍專案本來就多），但導入前應掃一遍與自己情境相關的 issue，特別是部署與權限類。
- **使用資料收集**：開源部署預設收集匿名使用資料，可用環境變數 `USAGE_STATS_ENABLED=false` 關閉。公司環境導入前應先決定這項設定。
- **貢獻門檻**：專案用 Vouch 機制，第一個 PR 需維護者背書才會被 review。想靠送 PR 影響 roadmap 的團隊要先知道這點。

## 建議試用方式（一個下午到一週）

1. **第 1 步（半天）**：用 all-in-one image 在測試機起服務，接一個非正式環境的服務，確認 logs 與 traces 能進來、能搜尋、能互相關聯。
2. **第 2 步（1–2 天）**：重演一次過去的正式環境事故：只用 ClickStack 查，記錄找到根因花多久、缺什麼資料。
3. **第 3 步（一週內）**：驗證告警、資料保留設定、權限與備份；估算一個月資料量下的儲存與查詢成本。
4. **決策門檻**：三步都過，再談遷移；任何一步卡住，先記錄卡點，不要用「之後再說」帶過。

## 注意事項

- 授權：MIT（LICENSE 著作權為 DeploySentinel, Inc.，2023）。
- 平台：all-in-one 以 Docker 為主；正式部署請看官方 deployment 文件，不要把測試用單機設定直接上線。
- 本篇為讀文件與 repo 資料的分析，未實際部署；星星數與 issue 數為 2026-12-24 快照，會隨時間變動。
- 試刊號寫「專案很新」需修正：repo 自 2023 年存在，前身為 HyperDX，新的是 ClickStack 品牌與 ClickHouse 官方整合，不是從零開始的專案。

## 總評

ClickStack 是「方向正確、門檻可控、但維運成本真實存在」的專案。對已經站在 ClickHouse／OpenTelemetry 上的團隊，它是低風險的下一步；對其他團隊，它是一個值得用一週驗證、而不是直接採購替代的選項。本刊維持試刊號的「值得關注」，並升級為：**符合上述情境者，值得排入試用**。
