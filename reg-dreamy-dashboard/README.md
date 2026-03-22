# 興櫃夢幻資料站 (Frontend Only)

純前端 React 儀表板，含兩大功能：

- `個股查詢`：輸入公司代號，顯示興櫃當日估值 + 前一年/前四季指標，並提供至少 4 張分析圖。
- `宏觀查詢`：顯示整體統計、門檻效應、產業分布與研究圖表牆。

## 開發

```bash
npm install
npm run dev
```

> 在 PowerShell 若遇到 `npm` 執行政策問題，請改用 `npm.cmd install`、`npm.cmd run dev`。

## 打包

```bash
npm run build
```

輸出在 `dist/`。

## Vercel 部署

1. 專案根目錄選擇 `reg-dreamy-dashboard`
2. Build Command: `npm run build`
3. Output Directory: `dist`

## 資料來源

- `/public/data/dashboard-data.json`：由現有結果 CSV 轉出的前端資料檔。
- `/public/charts/*.png`：宏觀研究圖表。
