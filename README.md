# Deal Sourcing Pipeline (Taiwan Startup / Awards / Grants / Incubators)

本專案是用來把台灣新創相關「獎項 / 補助 / 創育空間 / 展會」來源整理成可持續更新的 deal sourcing 名單。

目前已完成：

- 自動抽取 `政府新創資源總覽 PDF` 內嵌超連結（來源網址）
- 自動爬取 `新創圓夢網 > 創育機構` 條列清單（全分頁）與詳細頁欄位
- 產出 Google Spreadsheet 對應的 CSV 底稿（`Sheet 1` / `Sheet 2` 模板）
- 產出「創育機構進駐公司深挖佇列」供第 3 步二次爬取

## 目錄

- `configs/manual_sources_seed.csv`: 手動補充的來源清單（環境部獎項、展會、展期等）
- `data/raw/`: 原始抓取資料
- `data/processed/`: 清洗後輸出
- `scripts/run_deal_sourcing_pipeline.py`: 主流程
- `scripts/upload_google_sheets.py`: 上傳 Google Sheets（需服務帳號）

## 安裝

```powershell
python -m pip install -r requirements.txt
```

## 執行

```powershell
python scripts/run_deal_sourcing_pipeline.py
```

輸出重點：

- `data/processed/sheet1_sources.csv`
- `data/processed/sheet2_companies.csv`（目前為模板，待獎項/補助/進駐公司資料擴充）
- `data/processed/space_tenant_collection_queue.csv`
- `data/processed/pipeline_summary.json`

## 上傳到 Google Sheets（選用）

先準備：

- Google Service Account JSON 憑證
- 共享目標 Google Sheet 給該 service account email（編輯權限）

執行：

```powershell
python scripts/upload_google_sheets.py --spreadsheet-id <SPREADSHEET_ID> --creds path\\to\\service-account.json
```

## 下一步（第 3 步深度挖掘）

`創育機構` 詳細頁本身通常不含進駐公司名單，因此需要針對 `space_tenant_collection_queue.csv` 的官網做二次爬取/人工校對：

- 站內搜尋：`進駐企業 / 培育企業 / Portfolio / 團隊名單 / 進駐團隊`
- 活動 / 新聞頁面抽取歷屆入選團隊
- PDF / 年報 / 成果手冊（常見）

本專案已先把這個步驟需要的目標 URL 建好。
# tej
