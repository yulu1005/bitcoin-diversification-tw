# 01 市場資料來源與開發計畫

## 候選來源

| 資料 | 已核對文件 | 驗收重點 |
|---|---|---|
| 0050 | [TWSE 商品與配息](https://www.twse.com.tw/zh/ETFortune-institute/etfInfo/0050)、[分割公告](https://www.twse.com.tw/staticFiles/news/news/tsecnews/8a8216d696b406fc0196ce27c2e90063.pdf)、[FinMind](https://finmind.github.io/tutor/TaiwanMarket/Technical/) | TWSE 提供原始日價及公司行動。FinMind 還原價資料集限 backer／sponsor；Yahoo 0050.TW 還原價格列為備選。先確認來源是否已處理拆分與股息，再用 TWSE 原始價格與事件交叉驗證。 |
| BTC-USD | [Coinbase Exchange candles](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles) | 公開 60 秒 K 線，每請求至多 300 桶，缺成交可能無桶。取台北 13:30 前最後有成交的完整桶收盤；05:29 UTC 桶是優先候選，05:30 UTC 起桶不合格。不能以桶時間宣稱成交秒數。 |
| USD/TWD | [央行銀行間收盤匯率](https://www.cbc.gov.tw/tw/lp-645-1-2-60.html) | [歷年日資料](https://www.cbc.gov.tw/tw/lp-2151-1.html)按日期提供收盤匯率。[央行日更頁面](https://www.cbc.gov.tw/tw/lp-645-1-26-60.html)說明工作日 16:00–17:00 公布當天收盤；13:30 估值採此前最近一筆已發布的匯率，通常是前一外匯工作日。 |
| 無風險利率 | [臺灣銀行新臺幣存放款歷史利率](https://rate.bot.com.tw/twd) | 公開日期查詢、一般／大額及固定／機動欄位。確認歷史回應的實施日；週轉換規則與利率種類待確認。 |
| BTC/TWD | [MAX API](https://campaign.maicoin.com/en/api-document)、[MaiCoin K 線 SDK](https://github.com/maicoin/max-exchange-api-node/blob/master/docs/rest/classes/default.md) | 公開市場 K 線，待確認早期分鐘歷史、限流與缺桶。[BitoPro 公開 OHLC](https://github.com/bitoex/bitopro-official-api-docs)列為備選，歷史分鐘覆蓋未驗證。E6 依共同估值時點及重疊樣本比較。 |

0050 於 2025/06/11–06/17 暫停交易，6/18 恢復，分割比 1:4。驗證 6/10 與 6/18 的原始價格級距及還原後報酬，並另選現金股利除息日前後核對還原因子。原始收盤價與還原價分欄，股息與分割各只反映一次。週估值遵照 V5，6/9 當週採 6/10。

## 開發順序

1. 凍結資料來源、權限、日期、原始欄位、時區及合格估值規則，取得團隊對替代時點、最大允許延遲和資料缺口處理的確認。市場來源保持為研究前定義。
2. 由 0050 官方日價建立實際交易日需求表，納入 2019 年末共同估值及 2026/11/30 終點。為每個交易日建立台北 13:30 的 UTC 查詢視窗。
3. 共用下載模組提供逾時、有限次重試、速率限制、查詢分頁、本機快取及內容雜湊。保存公開來源回應、查詢參數、抓取時間、來源版本、欄位定義與回應是否截斷。金鑰只取本機環境。
4. 逐一實作資料取得，0050 以月分頁；幣價以交易時點小窗查詢並檢查桶邊界；匯率及利率保留各自來源的日期語義。驗證每個估值日的候選分鐘與延遲，避免以同日但尚未發布的匯率估值。缺值輸出缺口與原因。
5. 產出五類原始 CSV、下載清冊、來源可取得性報告及原始價格圖。BTC/TWD 屬補充實驗，覆蓋不足時列出可用範圍與未完成項目。
6. 在獨立路徑以同一批快照執行 Python 與 Notebook，顯示資料筆數、起迄日期、欄位和前後五筆。比較表格、數值與圖表來源資料，向使用者交付覆蓋報告後再推進 02。

如果 05:29 UTC 對應分鐘缺資料，評估同交易所更早的有效桶，或另一個可追溯來源在同一時點的歷史。前者影響價格新鮮度，後者可能引入交易所間價差。若僅剩較粗頻率，其收盤須早於估值截止，明列偏移與對同步報酬的影響，並在查看績效前確認。台北 13:29 對應 05:29 UTC。

## 00 抽查紀錄

- TWSE 2025 年 6 月日價回傳 6/10 收 188.65 元，6/18 收 47.57 元。用分割比換算後約為 +0.86% 的跨交易日價格變動。此抽查驗證原始價格級距，還原價與除息未抽查成功。
- MAX 回傳 2020/01/02 05:27、05:28、05:29 UTC 三根 K 棒，成交量均為零。持平價格列不可當作這三分鐘內的最後成交。
- Coinbase 抽查 2019/12/31、2020/01/02、2022/06/15、2025/06/18、2026/11/30 的估值窗口時遭遇不受信任的 TLS 憑證鏈，沒有採用其回傳價格。需在可信連線下重試並檢查完整覆蓋。
- 臺銀 2019/12/31 查詢路徑回傳 HTTP 200，仍須檢查實際回應的利率與生效日。

若 Coinbase 分鐘資料無法滿足覆蓋，可提請比較 Kraken XBT/USD。其[逐筆歷史 API 說明](https://support.kraken.com/au/articles/advanced-api-faq)提供 nanosecond 起點查詢，[官方分鐘封存](https://support.kraken.com/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data)目前止於 2026/09/30，仍須驗證 10–11 月逐筆資料和全期間的共同估值日覆蓋。採用前須確認單一來源可涵蓋全樣本，及交易場所改變的影響。

## 01 實作後的查詢結果

- Coinbase Exchange 與 [Advanced Trade 公開 K 線端點](https://docs.cdp.coinbase.com/api-reference/advanced-trade-api/rest-api/public/get-public-product-candles)均被本機 TLS 憑證驗證擋下。
- Kraken 獨立查詢 2019/12/31、2020/01/02、2022/06/15、2025/06/18 和 2026/11/30，五天都取得截止前逐筆成交及截止後回應，最接近截止的觀測距 13:30 約 1.69 至 56.64 秒。證據另存於 `results/data_quality/kraken_candidate_probe.csv` 和 `data/metadata/http_snapshots/candidate`。這五天屬抽查，尚須確認全期覆蓋及是否採用 Kraken。
- Yahoo Finance 還原價抽查回傳 HTTP 429。FinMind 還原價仍需具權限的 Token。0050 原始日價、股息公告與分割公告各自保留，待取得正式還原序列後核對。
- 臺銀歷史查詢回傳 Challenge Validation 頁面。資料來源報告保留解析失敗紀錄，沒有從現行牌告利率回填歷史值。

## Kraken 候選來源查驗

`scripts/validate_kraken_coverage.py` 依 0050 原始交易日重建查詢目標。預設重播本機快照，`--fetch` 可補查尚未保存的查詢，`--pilot` 僅核對每月首末交易日。逐筆以 Kraken 換頁游標讀到首筆 13:30 或之後的成交，保留嚴格早於估值截止的最後一筆正成交量交易。先查截止前兩分鐘，該時間窗無成交才擴至十五分鐘。報告保存成交價格、來源 epoch 時刻、距估值秒數，以及缺口狀態。最終可採用的價格新鮮度門檻須於實證前確認。

查驗使用 Kraken 公開端點，依官方建議將請求間隔維持在至少一秒，每個原始回應均留存雜湊。候選報告與正式 BTC/USD 原始資料檔分開保存。

- [逐筆歷史擷取說明](https://support.kraken.com/articles/360029077772-python-code-to-retrieve-historical-time-and-sales-trading-history-)
- [公開端點速率限制](https://support.kraken.com/articles/206548367-what-are-the-api-rate-limits-?mode=consumerapp)

## Kraken 核准與剩餘 01 缺口

使用者確認以 Kraken XBT/USD 在台北時間 13:30 前 300 秒內的最後成交作為正式觀測。01 以同一套成交解析器重播全期已封存的 Kraken 逐筆回應，保留 UTC 截止、成交秒數、時間差與美元價格。60、120 秒保留為覆蓋對照。

Yahoo Finance 候選歷史查詢已可讀，與 TWSE 對照時少 2021/04/06 一日，多五個 0050 分割停牌日與 2026/10/23，另有一筆 2022/08/02 Yahoo 股息事件未出現在 TWSE 清單。原始回應與雜湊已封存，差異見 `results/data_quality/0050_yahoo_candidate_discrepancies.csv`。候選序列待核對後再採用，FinMind 仍需具資料權限的 Token。

臺灣銀行歷史端點使用繁中參數重試 2020/01/02 與 2025/06/02，仍回傳 Challenge Validation。可供核對的歷史定存利率尚未取得。正式 02 驗收需處理這兩項缺口，已有資料可先做交易日、欄位、時間戳與價格範圍檢查。

## 臺銀利率缺口已補

臺銀直接歷史網頁受阻後，從[中央銀行牌告利率資訊網](https://cpx.cbc.gov.tw/BIRWEB/Range/RangeSelect)取得臺灣銀行通報的「定期存款／1 年／一般」固定與機動利率調整歷程。01 保存 2016/07/05 的起始基準與截至研究結束日所有異動，原始 JSON、查詢參數和內容雜湊均已封存。固定與機動兩欄分開保留，正式分析前仍需確認利率種類及週利率換算。可進行 02 的資料品質檢查，但正式驗收仍以 0050 還原價序列確認為限。
