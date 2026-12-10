# 比特幣風險分散效益研究｜完整專案開發規格

## 一、專案背景與開發任務

你是一位熟悉 Python、金融計量分析、量化投資研究、時間序列統計及金融資料工程的研究開發工程師。

請協助我建立並逐步開發以下學術研究專案：

**研究題目：比特幣納入台灣股票投資組合之風險分散效益研究——以 2020 年後市場資料為例**

專案名稱：`bitcoin-diversification-tw`

請先完整閱讀我提供的《研究計畫書 V5》及原始參考論文《Cryptocurrency as an Investable Asset Class: Coming of Age V4》，理解研究背景、研究動機、研究問題、研究假設、理論基礎、資料處理方式、投資組合配置方法、統計檢定及比較實驗。

本研究延伸 Borri et al.（2026）的研究觀點。原論文透過 Black–Litterman 模型，使用 2020 年後的市場資料進行配置估算，提出一般投資人及機構投資人的整體加密貨幣配置比例約為 3.1% 與 5.5%。

本研究不重新建構 Black–Litterman 模型，而是引用上述配置比例作為實驗情境，將研究延伸至台灣股票市場，以元大台灣50（0050）及比特幣（BTC）建立固定目標權重投資組合，檢驗少量配置比特幣是否具有風險分散效益。

原論文的配置比例是針對整體加密貨幣市場及多元資產組合所估算，本研究僅借用其配置比例進行情境延伸，不宣稱重現原論文的模型，也不宣稱 3.1% 或 5.5% 是台灣市場的最適比特幣配置比例。

本專案屬於學術研究實證專案，不是金融交易平台、機器學習預測專案或商業產品開發專案。

所有研究方法應以《研究計畫書 V5》為最高依據。若以下開發規格與研究計畫書存在不一致之處，請先列出差異及可能影響，等待我確認，不得自行修改研究方法。

## 二、Python 與 Jupyter Notebook 開發要求

本專案必須同時提供 Python（.py）及 Jupyter Notebook（.ipynb）兩種程式版本。

每一個研究階段均須建立名稱及編號相同的 Python 與 Jupyter Notebook 檔案，例如：

- `01_download_data.py`
- `01_download_data.ipynb`

兩個版本必須符合以下要求：

1. Python 與 Jupyter Notebook 必須具有相同的完整研究功能。
2. 兩者使用相同的輸入資料、研究參數、資料處理方式、數學公式、計算邏輯及執行順序。
3. 執行任一版本，均須能獨立完成該研究階段的全部工作。
4. Python 版本可以直接透過終端機執行。
5. Jupyter Notebook 版本可以透過 Restart Kernel and Run All 完整執行。
6. Notebook 不得只是讀取 Python 已經產出的 CSV、圖片或其他研究結果。
7. Notebook 不得只是透過 subprocess、終端機指令或 `%run` 執行對應的 Python 檔案，而沒有呈現該階段的實際程式流程。
8. Notebook 必須完整呈現該階段的資料載入、資料處理、計算、分析、視覺化及結果輸出過程。
9. 兩個版本必須產出相同的研究資料表、統計結果及圖表。
10. 兩個版本必須使用相同的亂數種子、資料快照及參數設定，確保結果一致。
11. 共用函式可以集中於 `src/`，但 Python 與 Notebook 必須以相同的研究步驟呼叫這些函式。
12. 不得讓 Notebook 依賴對應 Python 執行程式已經執行完成的結果，但可以依賴前一研究階段已正式驗收的輸出資料。
13. 建議以 Jupytext 或其他可驗證的同步機制維護 Python 與 Notebook 的程式內容，避免兩個版本因後續修改而產生差異。
14. 每完成一個階段，必須分別執行 Python 與 Notebook，檢查兩者輸出是否一致。
15. 數值比較須使用明確的浮點數容許誤差；下載時間、執行時間等非研究數值的中繼資訊可以不同，但研究結果必須一致。

Python 與 Notebook 的差異僅限於呈現形式：

| 項目 | Python | Jupyter Notebook |
|---|---|---|
| 資料載入 | 完整 | 完整 |
| 資料處理 | 完整 | 完整 |
| 數學計算 | 完整 | 完整 |
| 統計分析 | 完整 | 完整 |
| 投資組合回測 | 完整 | 完整 |
| 圖表產生 | 完整 | 完整 |
| 結果輸出 | 完整 | 完整 |
| 執行方式 | 終端機 | Notebook Cell |
| 研究說明 | 程式註解及日誌 | Markdown 及程式註解 |
| 中間結果 | 終端機及輸出檔案 | Cell 內直接呈現 |
| 最終研究結果 | 相同 | 相同 |

## 三、完整專案架構

請依照以下架構建立專案：

```text
bitcoin-diversification-tw/
│
├── config/
│   ├── settings.yaml
│   └── data_sources.yaml
│
├── data/
│   ├── raw/
│   │   ├── stock/
│   │   ├── crypto/
│   │   ├── forex/
│   │   └── risk_free/
│   ├── interim/
│   ├── processed/
│   └── metadata/
│
├── src/
│   ├── __init__.py
│   ├── config_loader.py
│   ├── data_loader.py
│   ├── data_validator.py
│   ├── preprocessing.py
│   ├── asset_analysis.py
│   ├── diversification.py
│   ├── portfolio.py
│   ├── transaction_cost.py
│   ├── metrics.py
│   ├── statistical_tests.py
│   ├── bootstrap.py
│   ├── sensitivity.py
│   └── visualization.py
│
├── scripts/
│   ├── 00_setup_project.py
│   ├── 01_download_data.py
│   ├── 02_validate_data.py
│   ├── 03_preprocess_data.py
│   ├── 04_asset_analysis.py
│   ├── 05_diversification_theory.py
│   ├── 06_portfolio_backtest.py
│   ├── 07_performance_evaluation.py
│   ├── 08_statistical_tests.py
│   ├── 09_sensitivity_analysis.py
│   └── 10_generate_results.py
│
├── notebooks/
│   ├── 00_setup_project.ipynb
│   ├── 01_download_data.ipynb
│   ├── 02_validate_data.ipynb
│   ├── 03_preprocess_data.ipynb
│   ├── 04_asset_analysis.ipynb
│   ├── 05_diversification_theory.ipynb
│   ├── 06_portfolio_backtest.ipynb
│   ├── 07_performance_evaluation.ipynb
│   ├── 08_statistical_tests.ipynb
│   ├── 09_sensitivity_analysis.ipynb
│   └── 10_generate_results.ipynb
│
├── results/
│   ├── data_quality/
│   ├── asset_analysis/
│   ├── diversification/
│   ├── backtest/
│   ├── performance/
│   ├── statistics/
│   ├── robustness/
│   ├── tables/
│   └── figures/
│
├── literature/
│   ├── papers/
│   ├── literature_matrix.csv
│   └── references.bib
│
├── tests/
│   ├── test_data_validator.py
│   ├── test_preprocessing.py
│   ├── test_diversification.py
│   ├── test_portfolio.py
│   ├── test_transaction_cost.py
│   ├── test_metrics.py
│   ├── test_bootstrap.py
│   └── test_output_consistency.py
│
├── docs/
│   ├── 研究計畫書_V5.docx
│   ├── methodology.md
│   ├── data_dictionary.md
│   ├── experiment_log.md
│   └── development_specification.md
│
├── logs/
├── main.py
├── requirements.txt
├── pyproject.toml
├── jupytext.toml
├── README.md
├── AGENTS.md
├── .env.example
└── .gitignore
```

各資料夾的功能如下：

- `config/`：統一管理研究參數、資料來源及實驗設定。
- `data/raw/`：保存未經修改的原始市場資料。
- `data/interim/`：保存資料處理過程中的中間結果。
- `data/processed/`：保存正式研究使用的資料。
- `data/metadata/`：保存資料來源、下載時間、資料涵蓋期間、版本及欄位資訊。
- `src/`：保存共用函式及核心研究計算邏輯。
- `scripts/`：保存各研究階段完整的 Python 執行程式。
- `notebooks/`：保存與 Python 執行程式具有相同功能的 Jupyter Notebook。
- `results/`：保存所有研究結果、資料表、統計檢定及圖表。
- `literature/`：保存原始論文及相關學術文獻。
- `tests/`：驗證資料處理、數學公式、回測邏輯及 Python 與 Notebook 的結果一致性。
- `docs/`：保存研究計畫書、開發規格、資料字典及實驗紀錄。
- `logs/`：保存程式執行紀錄、警告及錯誤訊息。

## 四、研究問題與研究假設

本研究主要包含以下研究問題：

| 編號 | 研究問題 |
|---|---|
| RQ1 | 2020 年後，0050 與 BTC 是否具備風險分散的理論條件？ |
| RQ2 | 配置少量 BTC 是否能降低台灣股票投資組合的波動風險，或改善風險調整後報酬？ |
| RQ3 | 不同 BTC 配置比例及市場階段如何影響風險分散效益？ |

研究假設如下：

| 編號 | 研究假設 |
|---|---|
| H1 | 0050 與 BTC 的相關係數低於兩者的波動率比值，具備極少量 BTC 配置降低投資組合變異數的理論條件。 |
| H2 | BTC 配置比例為 3.1% 與 5.5% 的投資組合，其年化波動率低於純 0050 投資組合。 |
| H3 | BTC 配置比例為 3.1% 與 5.5% 的投資組合，其 Sharpe Ratio 高於純 0050 投資組合。 |

所有假設均須透過實際市場資料進行驗證，不得預設研究結果支持假設。

若 V5 中的研究問題或假設具有更精確的定義，應以 V5 原文為準。

## 五、研究參數設定

所有研究參數應集中於 `config/settings.yaml`，不得將研究期間、資產配置比例、交易成本、統計檢定參數等分散硬編碼於各個程式。

初步研究設定如下：

| 項目 | 設定 |
|---|---|
| 研究期間 | 2020/01/01–2026/11/30 |
| 原始資料蒐集起始日 | 2019/12/01 |
| 原論文資料截止日 | 2025/09/06 |
| 股票資產 | 元大台灣50（0050） |
| 加密資產 | Bitcoin（BTC） |
| 統一計價幣別 | TWD |
| 時區 | Asia/Taipei |
| 共同估值時間 | 台股交易日 13:30 |
| 主要分析頻率 | 週頻 |
| 回測估值頻率 | 台股交易日日頻 |
| 年化週數 | 52 |
| 初始資金 | NT$1,000,000 |
| 配置方法 | 固定目標權重 |
| 再平衡頻率 | 每月一次 |
| 再平衡執行時間 | 月末訊號後的次一台股交易日收盤 |
| 股息處理 | 股息再投入 |
| 放空 | 不允許 |
| 槓桿 | 不允許 |
| 外部資金流 | 無 |
| 滾動相關視窗 | 52 週 |
| 壓力期定義 | 依 V5 定義，初步為台股最差 10% 週報酬 |
| 無風險利率 | 臺灣銀行一年期定期存款歷史利率代理 |
| Bootstrap 方法 | 配對 Stationary Bootstrap |
| Bootstrap 次數 | 10,000 次 |
| 平均區塊長度 | 8 週 |
| 區塊長度敏感度 | 4、12 週 |
| 信賴水準 | 95% |
| 顯著水準 | 5% |
| 多重比較校正 | Holm |
| 亂數種子 | 42 |

上述設定應逐項與 V5 核對。尚未確定的參數應明確標記為待確認，不得自行視為正式研究設定。

四組投資組合如下：

| 策略 | 0050 | BTC | 研究定位 |
|---|---:|---:|---|
| A | 100% | 0% | 基準組 |
| B | 96.9% | 3.1% | 文獻參考組一 |
| C | 94.5% | 5.5% | 文獻參考組二 |
| D | 90% | 10% | 敏感度對照組 |

B、C 為主要研究對象，D 為探索性及敏感度分析對象。

市場子期間：

| 子期間 | 日期 |
|---|---|
| P1 | 2020/01/01–2021/12/31 |
| P2 | 2022/01/01–2022/12/31 |
| P3 | 2023/01/01–2026/11/30 |

配置比例敏感度分析應包含：

`0%、1%、2%、3%、3.1%、4%、5%、5.5%、6%、7%、8%、9%、10%`

交易成本初步參考設定：

| 成本項目 | 比率 |
|---|---:|
| 0050 買賣手續費 | 0.1425% |
| 0050 賣出交易稅 | 0.1% |
| BTC 交易手續費 | 0.1% |
| BTC 單向價差成本 | 0.1% |

交易成本須與 V5 及實際交易市場規則核對。若採用 BTC-USD 價格換算為 TWD 的方式進行回測，必須說明是否納入實際換匯成本，以及所採用的交易成本假設是否符合研究情境。

## 六、完整研究程式開發流程

### 00_setup_project｜專案初始化

對應檔案：

- `scripts/00_setup_project.py`
- `notebooks/00_setup_project.ipynb`

開發目的：建立完整研究環境，確保所有研究階段共用相同的設定、路徑及套件環境。

開發內容：

- 建立完整專案資料夾。
- 檢查 Python 版本及必要套件。
- 建立統一的設定讀取機制。
- 驗證 YAML 設定檔格式。
- 驗證投資組合權重加總是否等於 1。
- 建立統一的 logging 機制。
- 建立專案根目錄定位方式，避免使用固定的本機絕對路徑。
- 建立 Python 與 Notebook 的同步及一致性檢查機制。
- 建立研究流程及研究問題對應表。

驗收標準：Python 與 Notebook 均可獨立完成初始化，並取得一致的環境及設定驗證結果。

### 01_download_data｜市場資料蒐集

對應檔案：

- `scripts/01_download_data.py`
- `notebooks/01_download_data.ipynb`

研究目的：取得完整且可追溯的原始市場資料。

資料需求：

| 資料 | 候選來源 | 所需內容 |
|---|---|---|
| 0050 | FinMind、Yahoo Finance、臺灣證券交易所 | 收盤價、還原價格、股息、分割資訊 |
| BTC-USD | Coinbase 或其他主要交易所 | 共同估值時點的歷史價格 |
| USD/TWD | 中央銀行或其他可驗證來源 | 歷史匯率及資料可用時間 |
| 無風險利率 | 臺灣銀行 | 一年期定期存款歷史利率 |
| BTC/TWD | MAX、BitoPro 或其他可驗證來源 | 本地市場價格，供穩健性分析 |

開發內容：

- 為各資料來源建立獨立下載函式。
- 驗證 API 可取得的歷史資料期間。
- 確認資料是否需要 API Key 或付費訂閱。
- 支援分頁下載、重試、速率限制及本地快取。
- 保存原始資料及資料來源資訊。
- 記錄下載時間、資料期間、時區、價格定義及欄位資訊。
- 顯示各資料集前後五筆資料、欄位名稱、資料筆數、最早及最晚日期。
- 產出原始價格走勢圖。
- 資料來源不可用時，輸出錯誤報告，不得使用虛構資料代替。

特別注意：BTC 為全年無休交易資產，0050 則有固定交易時間，因此不得直接使用不同時間定義的日收盤價格進行相關性分析。

應優先確認是否能取得 2020–2026 年間，每個台股交易日台北時間 13:30 或之前的有效 BTC 價格。

若無法取得完整歷史分鐘資料，請提出可行替代方案，說明資料時間差異及其對相關性、波動率及回測結果的影響，等待確認後再調整。

輸出檔案：

```text
data/raw/stock/0050_prices.csv
data/raw/crypto/btc_usd_prices.csv
data/raw/forex/usd_twd_rates.csv
data/raw/risk_free/risk_free_rates.csv
data/raw/crypto/btc_twd_prices.csv
data/metadata/download_manifest.csv
results/data_quality/source_availability.csv
```

驗收標準：主要研究資料須涵蓋完整研究期間及初始估值所需資料，並具備可驗證的來源及時間定義。Python 與 Notebook 應在使用相同原始資料快照時產出一致的資料內容。

### 02_validate_data｜資料品質檢查

對應檔案：

- `scripts/02_validate_data.py`
- `notebooks/02_validate_data.ipynb`

研究目的：確保後續研究不受錯誤價格、資料缺漏、股票分割或時間戳記錯誤影響。

開發內容：

- 檢查缺失值及缺失比例。
- 檢查重複日期及時間戳記。
- 檢查資料型態及欄位格式。
- 檢查零價格、負價格及無效匯率。
- 檢查交易日及資料期間完整性。
- 檢查 0050 在 2025 年股票分割前後的價格調整。
- 驗證還原價格是否包含股息及股票分割調整。
- 標記異常報酬，但不得任意刪除真實市場極端波動。
- 區分正常休市、停止交易及資料來源缺漏。
- 建立資料品質判定機制。

輸出檔案：

```text
results/data_quality/data_quality_report.csv
results/data_quality/missing_values.csv
results/data_quality/duplicate_records.csv
results/data_quality/split_validation.csv
results/data_quality/validation_summary.json
```

驗收標準：重大資料品質問題未解決前，不得進入正式資料前處理。兩個版本的資料品質判定及統計結果必須一致。

### 03_preprocess_data｜資料前處理

對應檔案：

- `scripts/03_preprocess_data.py`
- `notebooks/03_preprocess_data.ipynb`

研究目的：將不同市場、不同交易時間及不同計價幣別的資料轉換成可比較的研究資料。

開發內容：

- 統一時間戳記及台北時區。
- 建立台股交易日及共同估值時間。
- 對齊 0050 與 BTC 的估值時點。
- 使用估值時點之前已知的匯率。
- 將 BTC 美元價格換算為新台幣價格。
- 建立日頻及週頻共同估值資料。
- 以每週最後一個台股交易日作為週估值時點。
- 依 V5 處理無交易週，並標記沿用估值的資料。
- 計算日報酬率及週報酬率。
- 計算各週無風險利率。
- 標記市場子期間。
- 建立資料字典。

BTC 新台幣價格：

`BTC_TWD = BTC_USD × USD_TWD`

簡單報酬率：

`return_t = price_t / price_(t-1) - 1`

週無風險利率：

`weekly_rf = (1 + annual_rf) ** (1/52) - 1`

上述無風險利率轉換假設原始利率為有效年利率，實作前須確認來源的利率口徑。

所有報酬率統一以小數儲存，例如 5% 儲存為 0.05。

輸出檔案：

```text
data/processed/aligned_daily_prices.csv
data/processed/aligned_weekly_prices.csv
data/processed/daily_returns.csv
data/processed/weekly_returns.csv
data/processed/weekly_risk_free_rates.csv
```

`weekly_returns.csv` 至少包含：

```text
week_id
valuation_date
stock_return
btc_return
risk_free_return
market_period
is_carried_forward
```

驗收標準：所有價格及報酬率均可追溯至原始資料，不得使用未來資訊，不得將資料缺漏與正常休市混為一談。

### 04_asset_analysis｜資產特性分析

對應檔案：

- `scripts/04_asset_analysis.py`
- `notebooks/04_asset_analysis.ipynb`

對應研究問題：RQ1。

對應比較實驗：E1。

研究目的：在建立投資組合之前，先分析 0050 與 BTC 的個別風險報酬特性及資產之間的連動程度。

開發內容：

- 平均週報酬率。
- 累積報酬率。
- 年化報酬率。
- 年化波動率。
- 最大回撤。
- Pearson 相關係數。
- 共變異數。
- 報酬率偏態及峰度。
- 52 週滾動相關係數。
- 不同市場子期間的資產特性。
- 台股壓力期間的 BTC 表現。
- 依 V5 定義計算壓力期條件相關及下行 Beta。

輸出檔案：

```text
results/asset_analysis/asset_summary.csv
results/asset_analysis/correlation_matrix.csv
results/asset_analysis/covariance_matrix.csv
results/asset_analysis/rolling_correlation.csv
results/asset_analysis/stress_period_analysis.csv
results/asset_analysis/subperiod_asset_summary.csv
```

產出圖表：

- 0050 與 BTC 累積報酬走勢圖。
- 0050 與 BTC 報酬率分布圖。
- 資產報酬率散布圖。
- 52 週滾動相關係數圖。
- 不同市場階段波動率比較圖。
- 不同市場階段相關係數比較圖。

驗收標準：所有統計量均可由正式處理後資料重新計算，不得僅因兩資產相關係數較低，就直接宣稱 BTC 必然具有風險分散效益。

### 05_diversification_theory｜風險分散理論驗證

對應檔案：

- `scripts/05_diversification_theory.py`
- `notebooks/05_diversification_theory.ipynb`

對應研究問題：RQ1。

對應研究假設：H1。

對應比較實驗：E1。

研究目的：依據 Markowitz 現代投資組合理論，驗證少量配置 BTC 是否具備降低投資組合波動風險的理論條件。

雙資產投資組合變異數公式：

```text
portfolio_variance =
    (1-b)^2 × stock_variance
    + b^2 × btc_variance
    + 2 × b × (1-b) × correlation
      × stock_volatility × btc_volatility
```

其中 b 為 BTC 配置比例。

極少量 BTC 配置的風險分散條件：

```text
correlation < stock_volatility / btc_volatility
```

未受權重限制的最低變異數權重：

```text
b_star =
    (stock_variance
     - correlation × stock_volatility × btc_volatility)
    /
    (stock_variance + btc_variance
     - 2 × correlation × stock_volatility × btc_volatility)
```

不放空、不使用槓桿條件下的最低變異數權重：

```text
b_gmv = max(0, min(1, b_star))
```

理論波動降低區間：

```text
0 < b < 2 × b_star
```

上述區間須與可行權重範圍 0 至 1 取交集，並處理分母為零、波動率為零或其他特殊情況。

開發內容：

- 計算相關係數門檻。
- 計算實際相關係數與理論門檻的差異。
- 判斷極少量 BTC 配置是否具備分散條件。
- 計算未受限制的最低變異數權重。
- 計算不放空條件下的最低變異數權重。
- 計算理論有效配置區間。
- 判斷 3.1%、5.5%、10% 是否落在有效配置區間。
- 計算各配置比例的理論投資組合波動率。
- 依不同市場子期間重新計算理論條件。

輸出檔案：

```text
results/diversification/diversification_condition.csv
results/diversification/minimum_variance_weight.csv
results/diversification/theoretical_weight_curve.csv
results/diversification/subperiod_diversification.csv
```

產出圖表：

- BTC 配置比例與理論投資組合波動率關係圖。
- 相關係數與風險分散門檻比較圖。
- 不同市場階段的理論最低波動權重比較圖。

驗收標準：先使用 V5 的理論示例驗證公式及計算結果，再代入真實市場資料。

理論最低變異數權重僅用於解釋風險分散條件，不得作為重新設定主要投資組合權重的依據。

### 06_portfolio_backtest｜固定權重投資組合回測

對應檔案：

- `scripts/06_portfolio_backtest.py`
- `notebooks/06_portfolio_backtest.ipynb`

對應研究問題：RQ2。

對應比較實驗：E2。

研究目的：透過歷史回測檢驗不同 BTC 配置比例對台灣股票投資組合的影響。

開發內容：

- 建立四組初始資金相同的投資組合。
- 依目標權重進行初始建倉。
- 計算初始建倉交易成本。
- 依每日共同估值價格更新各資產部位價值。
- 保留每次再平衡之間的實際權重漂移。
- 每月最後交易日建立再平衡排程。
- 次一台股交易日依共同估值時點進行模擬成交。
- 計算股票與 BTC 的買賣金額。
- 計算手續費、交易稅及價差成本。
- 依扣除交易成本後的資產淨值重新配置。
- 保存每日投資組合淨值及實際資產權重。
- 建立每週投資組合淨報酬率。
- 保存每次再平衡的交易紀錄。

若使用還原價格進行回測，應明確區分總報酬價值指數與實際可成交價格。不得將還原價格直接解釋為真實成交價格或真實持有股數。

回測期間不得每日強制恢復目標權重，否則將不符合每月再平衡的研究設定。

輸出檔案：

```text
results/backtest/strategy_A_daily.csv
results/backtest/strategy_B_daily.csv
results/backtest/strategy_C_daily.csv
results/backtest/strategy_D_daily.csv
results/backtest/portfolio_weekly_returns.csv
results/backtest/rebalance_records.csv
results/backtest/transaction_costs.csv
```

每日回測結果至少包含：

```text
date
strategy
portfolio_value
stock_value
btc_value
stock_weight
btc_weight
target_stock_weight
target_btc_weight
daily_return
transaction_cost
is_rebalance
```

產出圖表：

- 四組投資組合淨值走勢圖。
- 各策略 BTC 實際權重變化圖。
- 各策略累積交易成本圖。
- 再平衡前後資產權重比較圖。

驗收標準：不得出現未記錄的資金流入、負持倉、負現金或槓桿。交易前後須符合資金守恆，且 Python 與 Notebook 的每日淨值及交易紀錄必須一致。

### 07_performance_evaluation｜投資組合績效評估

對應檔案：

- `scripts/07_performance_evaluation.py`
- `notebooks/07_performance_evaluation.ipynb`

對應研究問題：RQ2。

對應研究假設：H2、H3。

對應比較實驗：E2。

研究目的：比較各投資組合的風險報酬表現，判斷少量配置 BTC 是否降低波動風險，以及是否改善風險調整後報酬。

主要評估指標：

| 指標 | 研究用途 |
|---|---|
| 年化波動率 | 核心風險分散指標 |
| 最大回撤 | 衡量歷史下跌風險 |
| 累積報酬率 | 衡量整體投資績效 |
| 年化報酬率 | 衡量長期投資績效 |
| Sharpe Ratio | 衡量風險調整後報酬 |
| 累積交易成本 | 衡量配置及再平衡成本 |

開發內容：

- 建立統一績效計算函式。
- 使用週報酬率計算年化波動率。
- 使用每日共同估值淨值計算最大回撤。
- 計算年化報酬率及累積報酬率。
- 使用週超額報酬率計算 Sharpe Ratio。
- 計算各策略相對 A 基準組的波動率差異。
- 計算各策略相對 A 基準組的 Sharpe Ratio 差異。
- 計算累積交易成本。
- 建立績效比較表。

最大回撤須明確標示為台股共同估值時點下的最大回撤，不能宣稱已涵蓋 BTC 週末及盤中所有價格波動。

輸出檔案：

```text
results/performance/performance_summary.csv
results/performance/risk_comparison.csv
results/performance/drawdown_series.csv
results/performance/transaction_cost_summary.csv
```

產出圖表：

- 四組投資組合年化波動率比較圖。
- 四組投資組合最大回撤比較圖。
- 四組投資組合年化報酬率比較圖。
- 四組投資組合 Sharpe Ratio 比較圖。
- 投資組合歷史回撤走勢圖。
- 風險與報酬散布圖。

驗收標準：此階段僅進行描述性績效分析，不得在尚未執行統計檢定前宣稱績效差異具有統計顯著性。

### 08_statistical_tests｜統計檢定

對應檔案：

- `scripts/08_statistical_tests.py`
- `notebooks/08_statistical_tests.ipynb`

對應研究假設：H1、H2、H3。

對應比較實驗：E1、E2。

研究目的：判斷理論風險分散條件及投資組合績效差異是否具有統計證據。

開發內容：

- 建立配對時間序列 Bootstrap 抽樣機制。
- 使用 Stationary Bootstrap 保留時間序列相依性。
- 設定主要平均區塊長度為 8 週。
- 執行 10,000 次重抽樣。
- 計算 H1 分散條件統計量及信賴區間。
- 計算 B、C 相對 A 的波動率差異檢定。
- 計算 B、C 相對 A 的 Sharpe Ratio 差異檢定。
- 依 V5 指定的 Ledoit & Wolf 方法進行實作及驗證。
- 計算標準誤、檢定統計量、p 值及信賴區間。
- 依研究計畫書進行 Holm 多重比較校正。
- 執行區塊長度 4、8、12 週的敏感度分析。
- 依 V5 規劃執行 Circular Block Bootstrap 及檢定力分析。

特別注意：

所有策略必須使用相同的配對 Bootstrap 抽樣索引，以保留同一市場期間各投資組合報酬的相依性。

Ledoit & Wolf 的 studentized bootstrap 不等同於一般百分位數 Bootstrap。必須先閱讀相關方法論文，確認統計量、標準誤估計、虛無假設下的中心化方式及 p 值計算方式。

若無法完整實作原定統計檢定方法，請先提出替代方案及其限制，不得自行使用其他方法後仍標示為 Ledoit & Wolf 檢定。

輸出檔案：

```text
results/statistics/h1_test.csv
results/statistics/h2_test.csv
results/statistics/h3_test.csv
results/statistics/confidence_intervals.csv
results/statistics/bootstrap_sensitivity.csv
results/statistics/power_analysis.csv
```

產出圖表：

- Bootstrap 統計量分布圖。
- 波動率差異信賴區間圖。
- Sharpe Ratio 差異信賴區間圖。
- 不同區塊長度檢定結果比較圖。

驗收標準：兩個版本在相同資料、亂數種子及抽樣設定下，須產出一致的檢定結果。

未達統計顯著不得解釋為證明沒有差異。研究結論應區分描述性改善、統計證據及經濟上的實質效益。

### 09_sensitivity_analysis｜敏感度與穩健性分析

對應檔案：

- `scripts/09_sensitivity_analysis.py`
- `notebooks/09_sensitivity_analysis.ipynb`

對應研究問題：RQ3。

對應比較實驗：E3、E4、E5、E6。

研究目的：檢查風險分散效益是否受到 BTC 配置比例、市場階段、交易成本、再平衡方式及資料來源影響。

E3：配置比例敏感度分析。

針對 BTC 0% 至 10% 的配置比例進行回測，分析年化波動率、最大回撤、年化報酬率及 Sharpe Ratio 的變化。

E4：市場子期間分析。

比較 P1、P2、P3 的投資組合績效及風險分散條件，並依原論文資料截止日進行前後期間補充比較。

原論文資料截止日之後的分析屬於樣本期間延伸，不得宣稱為原論文發表後的前瞻性驗證。

E5：回測方法敏感度分析。

比較每月再平衡與買進持有策略，以及含交易成本與不含交易成本的研究結果。

E6：資料來源敏感度分析。

比較 BTC-USD 經匯率換算後的 TWD 價格與本地 BTC/TWD 交易市場價格。

所有實驗應共用 06 的回測引擎及 07 的績效計算函式，不得為每項實驗重新撰寫不同的回測邏輯。

理論均值變異數曲線與實際歷史回測的風險報酬結果必須分開呈現，不得將所有歷史回測點直接稱為效率前緣。

輸出檔案：

```text
results/robustness/weight_sensitivity.csv
results/robustness/subperiod_performance.csv
results/robustness/paper_cutoff_comparison.csv
results/robustness/rebalancing_comparison.csv
results/robustness/cost_sensitivity.csv
results/robustness/data_source_comparison.csv
results/robustness/mean_variance_curve.csv
```

產出圖表：

- BTC 配置比例與年化波動率關係圖。
- BTC 配置比例與 Sharpe Ratio 關係圖。
- 不同市場階段績效比較圖。
- 再平衡與買進持有策略比較圖。
- 交易成本敏感度比較圖。
- 不同資料來源研究結果比較圖。
- 理論均值變異數風險報酬曲線。

驗收標準：每項比較實驗只改變指定研究變因，其他研究條件應保持一致。若補充資料來源無法取得，應如實標記該實驗尚未完成。

### 10_generate_results｜研究成果整合

對應檔案：

- `scripts/10_generate_results.py`
- `notebooks/10_generate_results.ipynb`

對應研究問題：RQ1、RQ2、RQ3。

對應研究假設：H1、H2、H3。

對應比較實驗：E1–E6。

研究目的：將所有實證結果整合成可供期末報告及學術簡報使用的研究成果。

開發內容：

- 整合資產特性分析結果。
- 整合風險分散理論驗證結果。
- 整合四組投資組合回測結果。
- 整合績效評估及統計檢定結果。
- 整合敏感度及穩健性分析結果。
- 建立研究問題與研究結果對應表。
- 建立研究假設驗證結果表。
- 建立與原論文及其他學術文獻的比較架構。
- 統一研究圖表格式及數值單位。
- 輸出研究限制及待確認事項。

最終研究績效表至少包含：

| 指標 | A：0% | B：3.1% | C：5.5% | D：10% |
|---|---|---|---|---|
| 累積報酬率 | 待計算 | 待計算 | 待計算 | 待計算 |
| 年化報酬率 | 待計算 | 待計算 | 待計算 | 待計算 |
| 年化波動率 | 待計算 | 待計算 | 待計算 | 待計算 |
| 最大回撤 | 待計算 | 待計算 | 待計算 | 待計算 |
| Sharpe Ratio | 待計算 | 待計算 | 待計算 | 待計算 |
| 波動率差異 | 基準 | 待計算 | 待計算 | 待計算 |
| Sharpe Ratio 差異 | 基準 | 待計算 | 待計算 | 待計算 |
| 累積交易成本 | 待計算 | 待計算 | 待計算 | 待計算 |

輸出檔案：

```text
results/tables/final_performance_summary.csv
results/tables/hypothesis_summary.csv
results/tables/experiment_summary.csv
results/tables/literature_comparison.csv
results/figures/
results/research_results.md
```

驗收標準：所有數值及圖表必須來自實際執行結果。不得預先撰寫支持研究假設的結論，也不得生成不存在的研究成果。

## 七、Jupyter Notebook 統一撰寫格式

每份 Notebook 必須包含以下內容：

1. 本階段研究目的。
2. 對應研究計畫書章節。
3. 對應研究問題及研究假設。
4. 本階段輸入與輸出。
5. 理論基礎及計算公式。
6. 載入套件與研究設定。
7. 載入資料。
8. 資料檢查。
9. 完整程式執行流程。
10. 中間計算結果。
11. 最終結果資料表。
12. 視覺化分析。
13. 結果解讀。
14. 資料及研究方法限制。
15. 輸出檔案。
16. 本階段驗收結果。
17. 本階段研究結論。

Notebook 必須使用繁體中文 Markdown 說明每個程式區塊的研究目的、使用方法及計算邏輯。

每個重要程式區塊應說明：

- 為什麼需要執行這個步驟？
- 使用什麼資料？
- 使用什麼方法或公式？
- 計算結果代表什麼？
- 如何對應研究問題？
- 有哪些假設及限制？

Notebook 不應只有大量程式碼，也不應只有結果圖表。必須能作為完整的研究過程紀錄。

## 八、Python 程式統一撰寫格式

每份 Python 程式必須具有與對應 Notebook 相同的完整研究流程。

程式應包含：

- 檔案用途及研究目的說明。
- 對應研究計畫書章節。
- 輸入資料及輸出檔案說明。
- 必要套件匯入。
- 設定檔讀取。
- 資料載入及驗證。
- 完整研究計算流程。
- 圖表產生及儲存。
- 結果輸出。
- Logging。
- 例外處理。
- 執行結果摘要。
- `if __name__ == "__main__":` 執行入口。

建議使用 Jupytext 的 percent cell 格式，例如 `# %%` 及 `# %% [markdown]`，讓 Python 與 Notebook 可以維護相同的程式區塊。

共用函式應具備清楚的函式說明、參數定義、回傳值及必要的型別提示。

不得將整個研究專案寫在單一 Python 檔案或單一 Notebook。

## 九、Python 與 Notebook 結果一致性驗證

每完成一個研究階段，必須執行以下驗證：

1. 使用相同的原始資料快照。
2. 使用相同的設定檔。
3. 使用相同的 Python 套件環境。
4. 使用相同的亂數種子。
5. 分別執行 Python 與 Jupyter Notebook。
6. 使用獨立的測試輸出位置，避免其中一個版本覆寫另一個版本的結果。
7. 比較兩者輸出的 CSV 欄位、資料筆數及資料排序。
8. 比較兩者的數值計算結果。
9. 比較兩者的統計檢定結果。
10. 比較兩者的圖表來源資料、標題、圖例及數值。
11. 檢查是否存在缺少的輸出檔案。
12. 產出一致性驗證報告。

建立：

```text
tests/test_output_consistency.py
results/data_quality/output_consistency_report.csv
```

一致性驗證報告至少包含：

```text
stage
python_output
notebook_output
row_count_match
column_match
numeric_values_match
plot_data_match
validation_status
error_message
```

兩個版本未通過一致性驗證前，不得將該階段標記為正式完成。

## 十、開發環境及套件

建議使用 Python 3.11，並建立獨立虛擬環境。

初步套件包含：

```text
numpy
pandas
scipy
statsmodels
arch
matplotlib
requests
yfinance
PyYAML
python-dotenv
jupyterlab
notebook
ipykernel
jupytext
nbformat
nbconvert
pytest
tqdm
openpyxl
```

若需要台股交易日曆套件或其他金融資料套件，應先確認其市場涵蓋範圍及資料正確性再加入。

所有套件完成安裝及相容性測試後，應鎖定實際使用版本。

所有程式、Notebook、Markdown 及 CSV 檔案應使用 UTF-8 編碼。

圖表應使用可正常呈現繁體中文的字型，避免中文亂碼及缺字問題。

## 十一、專案開發限制

請將以下規則寫入 `AGENTS.md`，並在整個專案開發過程中遵守：

- 所有研究方法以研究計畫書 V5 為依據。
- 不得重新建構 Black–Litterman 模型。
- 不得使用機器學習預測資產報酬率或波動率。
- 不得自行加入其他股票、ETF、債券或加密貨幣。
- 不得自行變更研究期間、配置比例及研究假設。
- 不得自行求解並採用最適資產配置策略。
- 不得使用未來資訊。
- 不得透過事後調整參數改善回測績效。
- 不得刪除不支持研究假設的實證結果。
- 不得任意填補缺失資料。
- 不得使用虛構資料代替真實市場資料。
- 單元測試可以使用明確標記的人工測試資料，但不得混入正式研究資料。
- 不得將理論最低變異數權重直接解釋為實際最適投資比例。
- 不得將 Sharpe Ratio 改善直接解釋為波動風險降低。
- 不得將未達統計顯著解釋為證明沒有差異。
- 不得宣稱尚未執行的程式已通過測試。
- 不得宣稱尚未完成的研究方法已成功實作。
- 不得將 API Key、密碼或其他敏感資訊寫入程式或 Git 儲存庫。
- Python 與 Notebook 必須具有相同的完整研究功能。
- 所有研究參數集中於 YAML 設定檔。
- 程式註解及 Notebook 說明使用繁體中文。
- 程式變數、函式及檔案名稱使用英文。
- 每個研究階段均須保存輸入、輸出、執行紀錄及驗收結果。
- 所有研究結果必須具有可追溯性及可重現性。

## 十二、實際開發順序

本專案採取逐階段開發及驗收方式。

完整開發順序：

```text
00 專案初始化
    ↓
01 市場資料蒐集
    ↓
02 資料品質檢查
    ↓
03 資料前處理
    ↓
04 資產特性分析
    ↓
05 風險分散理論驗證
    ↓
06 固定權重投資組合回測
    ↓
07 投資組合績效評估
    ↓
08 統計檢定
    ↓
09 敏感度與穩健性分析
    ↓
10 研究成果整合
```

每完成一個階段，必須先執行 Python、Notebook、單元測試及結果一致性驗證，並提供研究結果及問題說明。

確認該階段正確後，才能進入下一階段。

## 十三、本次開發任務

請先完整閱讀本開發規格及研究計畫書 V5，並執行以下工作：

1. 檢查目前專案環境及既有檔案。
2. 核對研究計畫書與本開發規格的所有研究設定。
3. 列出兩者存在的差異及尚未確認的參數。
4. 建立完整專案資料夾架構。
5. 建立 README.md。
6. 建立 AGENTS.md。
7. 建立 requirements.txt。
8. 建立 pyproject.toml。
9. 建立 jupytext.toml。
10. 建立 .gitignore 及 .env.example。
11. 建立 config/settings.yaml。
12. 建立 config/data_sources.yaml。
13. 建立 src/config_loader.py。
14. 完成 00_setup_project.py。
15. 完成 00_setup_project.ipynb。
16. 建立 01–10 的 Python 與 Notebook 對應檔案骨架，並明確標示尚未實作的功能。
17. 建立 Python 與 Notebook 的同步機制。
18. 建立 Python 與 Notebook 的輸出一致性測試機制。
19. 確認 0050、BTC-USD、USD/TWD、無風險利率及 BTC/TWD 的歷史資料取得方式。
20. 特別確認 BTC 歷史估值時點資料的可取得性。
21. 特別確認 0050 還原價格、股息及股票分割的處理方式。
22. 提出 01_download_data.py 與 01_download_data.ipynb 的詳細開發計畫。

本次僅完成專案初始化、完整架構建立及資料來源確認，不得直接完成所有研究程式或開始正式投資組合回測。

完成後，請提供：

- 實際建立的完整專案架構。
- 已完成的檔案及功能。
- Python 與 Notebook 的同步方式。
- Python 環境及套件安裝結果。
- 已執行的測試及測試結果。
- Python 與 Notebook 的一致性驗證結果。
- 資料來源可取得性報告。
- 研究計畫書與開發規格的差異。
- 尚未解決的問題。
- 下一階段的詳細開發計畫。

完成上述工作後請停止，等待我確認，再開始正式開發 01_download_data.py 及 01_download_data.ipynb。