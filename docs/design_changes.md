# 研究設計變更紀錄

本紀錄整理《研究計畫書 V10》附錄和本機驗收紀錄。主樣本仍為 2020/01/01–2026/11/30，BTC 權重為 0%、3.1%、5.5%、10%。主檢定仍採配對 Stationary Bootstrap，平均區塊 8 週、10,000 次重抽樣，H2 與 H3 各自以 Holm 校正，顯著水準 5%。

| 項目 | 原設計 | V10 口徑與決定時點 | 工作區證據 |
| --- | --- | --- | --- |
| 0050 價格 | FinMind／Yahoo 還原價 | V6 於 12/8 記入證交所收盤、股息與分割公告重建含息指數。 | [驗收紀錄](experiment_log.md)記載 12/4 正式 02、03 已採此口徑。 |
| BTC 美元價格 | Coinbase 分鐘 K 線，視資料可得性 | V5 預留替代來源。V6 記入 Kraken 的 XBT/USD，取台北 13:30 前 300 秒內最後一筆成交。 | 來源核對的 1,695 日皆有合格成交。該數字屬來源核對範圍，E6 的比較樣本另計。 |
| 無風險利率 | 臺銀一年期定存 | V6 明訂採週初前已生效的固定定存年利率並換算等效週利率。 | 03 儲存兩種利率。正式 Sharpe 採固定利率。 |
| 不完整週與 HAC | 細節未明定 | V6 記入保留首尾不完整週、採固定 8 週截尾 Bartlett HAC。 | 正式 03 保留兩個不完整週。08 的主輸出記載 HAC 為 8 週。 |
| H1、壓力期與顯著判定 | H1 只報點估計，壓力期直接比較條件相關與全期相關 | V10 附錄記載 V5 已補 H1 區間、常態截斷基準、Circular 敏感度，並以 Holm 調整後 p 值判讀 H2、H3。 | [壓力期](../results/asset_analysis/stress_period_analysis.csv)、[H1](../results/statistics/h1_test.csv)、[重抽樣敏感度](../results/statistics/bootstrap_sensitivity.csv)。 |
| P3 | 現貨 ETF 上市後時期 | V5 改稱市場復甦期，涵蓋 2024 年現貨 BTC ETF 上市事件。P3 的起點維持 2023/01/01。 | [子期間結果](../results/robustness/subperiod_performance.csv)。 |
| E6 | 以本地 BTC/TWD 比較回測 | V6–V8 在檢查資料覆蓋後，改為描述 MAX 估值分鐘成交覆蓋及配對價格溢價。 | [覆蓋表](../results/robustness/data_source_comparison.csv)顯示 735／1,674 日於估值分鐘有正成交量。735 個日期的[配對溢價表](../results/v10_supplement/local_premium_summary.csv)已產出。 |
| 檢定力 | 原規劃於實證前評估 | V10 附錄記載 V7 於正式檢定後補做模擬，用於解讀未顯著結果。 | 08 主檢定目錄保留原先的待辦表。本次的[獨立模擬](../results/v10_supplement/power_analysis.csv)另由 V10 補充入口產出，C 組 362 週估計為 15.0%，V10 原載為 24.5%。 |

「寫入計畫書」與「首次採用」是兩個時間點。現有驗收紀錄可以連結正式資料、回測與檢定，但不足以還原所有設定決策與重跑的先後。V10 §7.5 記載以 08c 比較 HAC 截尾 0、4、12 週、機動定存利率及排除首尾兩個不完整週。[08c 重跑結果](../results/v10_supplement/settings_inference.csv)的 Holm p 為 0.4080–0.4900，與 V10 按兩位小數呈現的範圍一致。主設定及五種敏感度情境均支持 H1，H2、H3 各比較皆未達顯著。
