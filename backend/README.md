# oss-weekly-zh 後端

Python 3.12 + FastAPI。負責抓 GitHub API、篩選分類、保存歷史數據，
並提供排行榜、分類、搜尋與歷史期數 API 給前端（Vue 3 + Vite）使用。

目前階段：**骨架**（2026-12-22）。只有根目錄與健康檢查 endpoint，
資料庫 schema 與排行榜 API 在後續步驟加入；期間網站由 `docs/` 的
靜態版維持上線，不中斷。

## 結構

```text
backend/
├── app/
│   ├── __init__.py   # 套件版本
│   ├── config.py     # 環境變數設定（Settings）
│   └── main.py       # FastAPI app factory、/ 與健康檢查
├── tests/
│   └── test_health.py
├── requirements.txt
└── requirements-dev.txt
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
| `OSS_WEEKLY_DATABASE_URL` | `sqlite:///./oss_weekly.db` | 資料庫位置（schema 步驟起使用） |

## 測試

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```
