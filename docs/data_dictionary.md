# 資料字典

階段 00 的 `setup_report.csv` 使用 `check,value`，涵蓋 Python 與套件版本、策略與來源個數、待定項數、兩份設定檔 SHA-256。完整驗收表另記錄雙入口輸出路徑、欄與列是否對齊、數值比較、圖表資料比較及錯誤。

階段 01 預計保留原生欄位與來源中繼資訊。BTC 保留 UTC 桶起訖及關閉價格，0050 保留原始收盤與總報酬還原序列識別，匯率保存報價日與可確認的發布時間，定存保存掛牌和生效日期。正式欄位與型別於實作 01 時依 API 回應核對。

## 01 已實作欄位

| 產物 | 說明 |
|---|---|
| `data/raw/stock/0050_prices.csv` | 證交所原始 OHLC 與成交股數，日期為台北交易日。 |
| `0050_adjusted.csv`、`0050_dividends.csv`、`0050_splits.csv` | 還原收盤、除息與發放日和每單位現金股利、分割恢復交易日及單位數分開保存。 |
| `btc_usd_prices.csv`、`btc_twd_prices.csv` | 查詢所屬台北日期、UTC 估值時刻、UTC 桶起訖、桶 OHLC 與成交量。MAX 零成交量桶仍保留於原始資料。 |
| `usd_twd_rates.csv` | 外匯報價日期、每美元新台幣。工作日的收盤值要在發布後才可用，故估值對齊留待後續階段。 |
| `risk_free_rates.csv` | 利率異動生效日、固定與機動的一年期一般定存年息百分比。 |
| `download_manifest.csv` | 供應者、查詢 URL、查詢鍵、HTTP 擷取狀態、UTC 擷取時間、原始內容 SHA-256、錯誤。 |
| `valuation_coverage.csv` | 逐一比較每個從 0050 原始資料觀察到的交易日。標記截止前一分鐘有成交、只有較早候選、查詢失敗、查詢成功但無正成交量，或尚未嘗試。 |
| `stock_month_coverage.csv` | 研究請求範圍逐月的原始股價觀察天數，用於揭露整月缺漏。 |

## BTC/USD 正式來源更新

`btc_usd_prices.csv` 每個合格的 0050 交易日有一筆 Kraken 成交。欄位為 `date`（台北交易日）、`valuation_utc`（13:30 的 UTC 等值）、`last_trade_epoch_utc`（Kraken 原始 Unix 秒數，可含小數）、`seconds_before_cutoff`（距截止秒數）、`price_usd`（成交價格）。BTC/TWD 保留 MAX 的原始分鐘桶欄位。

`valuation_coverage.csv` 的 BTC/USD 欄位另含距截止秒數與 API 頁數，採用條件為時間差大於零且不超過 300 秒。`download_manifest.csv` 的 `snapshot_path` 區分一般市場快照與 Kraken 逐筆快照。

`risk_free_rates.csv` 目前採央行收錄的臺銀一年期一般定期存款歷程，每列是原始生效日，故 `date` 與 `effective_date` 相同。第一列可早於價格資料起始日，代表起日適用的歷史基準。固定與機動是年息百分比，原始階段保留兩欄，週頻換算在後續階段另行確認。

## 03 正式前處理欄位

| 產物 | 關鍵欄位與用途 |
|---|---|
| `aligned_daily_prices.csv` | `date` 為台北交易日，`is_baseline` 標示 2019 年末共同估值。保留原始 0050 收盤 `stock_close_twd`、含息指數 `stock_total_return_index`、Kraken 成交時間、`fx_quote_date` 與換算後的 `btc_twd`。 |
| `aligned_weekly_prices.csv` | `week_id` 為 ISO 週，`week_start`、`week_end` 為台北日曆週起訖，`valuation_date` 為實際共同估值日。 |
| `daily_returns.csv` 與 `weekly_returns.csv` | 股票與 BTC 以小數表示簡單報酬。日頻基準列的報酬留空。週頻 `is_carried_forward` 為無交易週沿用估值，`is_partial` 標示研究期首尾不完整週。 |
| `weekly_risk_free_rates.csv` | 週初前最後一筆已生效臺銀定存年息，兩種等效週報酬並列。`weekly_returns.csv` 的 `risk_free_return` 使用固定利率版本。 |
