# PSA Status Tracker — Python Minimal (FastAPI + SQLite)

超精簡版後端（FastAPI）＋前端（單一 HTML）。支援：
- `GET /api/status/{tracking_id}`：客戶查詢進度
- `POST /api/admin/update`：管理者/自動流程更新狀態（Bearer Token）
- `POST /api/admin/bulk`：批次更新

> 供教學/原型用途。若與第三方（PSA/BGS/CGC）整合，請遵守其服務條款。

## 快速開始
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 初始化資料庫（建表＆示範資料）
python -m app.seeds --init --seed

# 跑伺服器
uvicorn app.main:app --reload --port 8787
```

打開 `client/index.html`，如果後端不是 localhost:8787，請在檔案內改 `API_BASE`。

## .env 設定
建立 `.env`：
```
ADMIN_TOKEN=change-me
DATABASE_URL=sqlite:///./psa.sqlite
ALLOW_ORIGINS=*
```

## 資料模型
- `submissions(id, tracking_id, psa_order_no, customer_name, customer_email, notes, created_at)`
- `cards(id, submission_id, title, cert_no, grade, created_at)`
- `status_events(id, submission_id, phase, detail, created_at)`

Phase 建議值：`received | order_preparing | docs_review | grading | encapsulation | qc | complete | shipped`

## API 範例
### 查詢
`GET /api/status/WL-240001`
回傳：追蹤編號、PSA 訂單、步驟完成情況、卡片清單。

### 單筆更新
```
POST /api/admin/update
Authorization: Bearer <ADMIN_TOKEN>
Content-Type: application/json

{
  "trackingId": "WL-240001",
  "phase": "grading",
  "detail": "Batch #12",
  "cardUpdates": [
    {"id": 1, "cert_no": "12345678", "grade": "PSA 10"}
  ]
}
```

### 批次更新
```
POST /api/admin/bulk
Authorization: Bearer <ADMIN_TOKEN>
{
  "rows": [
    {"trackingId":"WL-240001","phase":"qc","detail":"passed"},
    {"trackingId":"WL-240001","phase":"complete"}
  ]
}
```

## 注意事項
- 公開 API 請加上 rate limit / CAPTCHA（此範例未內建）。
- 避免自動登入抓取第三方網站（可能違反 ToS）。
- 僅對客戶顯示必要資料，避免洩露個資。