# 比特幣納入台灣股票投資組合之風險分散效益研究

以 0050 為基準，研究 2020–2026 年四組 BTC 固定目標權重的表現。00–10 涵蓋初始化、資料快照重播、品質驗收、回測、推論與結果彙整。主回測與 H1–H3 已有正式輸出。

## 執行 00

由本目錄執行。初始規格建議 Python 3.11。本機採可用版本，本次驗收使用 Windows Python 3.14.7，重建相同環境時使用 `requirements.lock.txt`。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/00_setup_project.py
.\.venv\Scripts\python.exe -m jupyterlab
.\.venv\Scripts\python.exe -m pytest -q
```

在 JupyterLab 開啟 `notebooks/00_setup_project.ipynb` 並重新啟動核心後執行全部儲存格。Notebook 和腳本各自讀取設定和產生摘要。驗收在獨立暫存目錄比較表頭、筆數、順序及數值，容許誤差為相對 1e-10、絕對 1e-12。00 沒有研究圖表。

## 更新 Python 與 Notebook

以 `scripts/` 的 percent 格式為版本來源。修改後從專案根目錄執行 `python -m jupytext --to ipynb --output notebooks/<同名>.ipynb scripts/<同名>.py`，再以同一個虛擬環境執行測試。開啟配對 Notebook 後也可使用 Jupytext 的配對同步功能。兩處都有修改時先人工合併。

## 研究文件

- [專案結構](docs/project_structure.txt)
- [方法與執行設定](docs/methodology.md)
- [V10 研究設計變更與驗證狀態](docs/design_changes.md)
- [文獻筆記](docs/literature_notes.md)
- [研究結果與討論](docs/results_discussion.md)
- [程式產生的正式結果摘要](results/research_results.md)
- [資料來源與階段 01 開發計畫](docs/stage_01_plan.md)
- [資料字典](docs/data_dictionary.md)
- [開發與驗收紀錄](docs/experiment_log.md)

## 公開資料與重跑入口

公開版包含分析使用的原始與處理後市場資料、來源清冊、證交所交易日驗證所需的回應，以及結果表和圖。可從 02 檢查現成資料，或直接執行後續分析。從來源重新蒐集的 01 需要另外提供完整 HTTP 快照或重新擷取來源。

## 執行 01（需要來源快照）

由專案根目錄使用研究虛擬環境執行。預設使用已封存的研究期間快照；Notebook 使用同一套設定與快照。

```powershell
./.venv/Scripts/python.exe scripts/01_download_data.py
```

設定 `BITCOIN_FETCH=1` 可蒐集尚未保存的查詢。設定 `BITCOIN_DOWNLOAD_PROFILE=probe` 可改用抽查期間，樣本輸出放在 `results/data_quality/stage_01_probe`。也可用 `BITCOIN_DOWNLOAD_OUTPUT` 指定獨立輸出根目錄。原始 HTTP 回應、錯誤與雜湊保存在 `data/metadata/http_snapshots`，CSV 清冊逐筆對應該快照。若來源問題已排除並需重試既有失敗查詢，使用 `BITCOIN_DOWNLOAD_SNAPSHOT` 指向新的快照資料夾。FinMind 僅於另行指定其為還原價來源時使用，金鑰由本機 `FINMIND_TOKEN` 環境變數提供。

研究期間雙入口驗收：

```powershell
$env:BITCOIN_TEST_DOWNLOAD_PROFILE = 'research'
./.venv/Scripts/python.exe -m pytest -q tests/test_market_download.py
```

一致性測試比較兩個入口是否重現相同輸出。資料是否足以進入 02，應另查來源、股票月份及 BTC 估值覆蓋報告。

01 正式 BTC/USD 已改用 Kraken，預設逐筆快照位於 `data/metadata/http_snapshots/kraken_coverage`。重播其他 Kraken 快照可用 `BITCOIN_KRAKEN_SNAPSHOT` 指定路徑。只採用距共同估值不超過 300 秒且嚴格早於共同估值的最近成交。

臺銀一年期一般定存利率改由央行牌告歷程重播。預設快照是 `data/metadata/http_snapshots/cbc_rate_history`，可用 `BITCOIN_RATE_SNAPSHOT` 指定其他保存路徑。

## 執行 02

```powershell
./.venv/Scripts/python.exe scripts/02_validate_data.py
./.venv/Scripts/python.exe -m pytest -q tests/test_data_validator.py
```

Notebook 位於 `notebooks/02_validate_data.ipynb`，可從同一份 01 快照獨立重跑。品質報告與 `validation_summary.json` 位於 `results/data_quality`。異常標記原樣保留，`stage_03_ready` 記錄重大缺口是否已排除。可用 `BITCOIN_VALIDATION_RAW`、`BITCOIN_VALIDATION_MANIFEST` 與 `BITCOIN_VALIDATION_OUTPUT` 指定其他快照或驗收目錄。

## 0050 候選重建與 03 預覽

```powershell
./.venv/Scripts/python.exe scripts/preview_0050_total_return.py
$env:BITCOIN_PREPROCESS_PREVIEW = '1'
./.venv/Scripts/python.exe scripts/03_preprocess_data.py
```

候選資料、候選版 02 與 03 日週資料都保存在 `results/data_quality/0050_reconstruction`。03 Notebook 讀取同一份候選快照。正式模式以正式 02 的摘要及輸入雜湊為前置條件，且須明確設定 `preprocessing.risk_free_variant`、`include_partial_weeks` 與 `risk_free_timing`。預覽可透過 `BITCOIN_PREPROCESS_OUTPUT` 指定另一個獨立目錄。

## 正式 03 日／週資料

使用者已確認採用證交所收盤及公司行動重建的 0050 含息總報酬指數、臺銀一年期固定定存週等效利率，以及保留標記的首尾不完整週。01 正式重播會重建 0050 含息指數。更新正式輸入後，依序重跑 02 與 03：

```powershell
$env:BITCOIN_PREPROCESS_PREVIEW = '0'
./.venv/Scripts/python.exe scripts/02_validate_data.py
./.venv/Scripts/python.exe scripts/03_preprocess_data.py
```

正式 03 寫入 `data/processed`。共同估值資料保留 BTC/USD 成交時間與估值前匯率報價日。0050 含息指數與未調整原始收盤價分欄保存。

## 執行 V10 補充分析

沿用正式 03、06 的資料以及 01 保存的 MAX 分鐘 K 線。依序執行補充分析與 10 成果整合。

```powershell
./.venv/Scripts/python.exe scripts/08_v10_supplement.py
./.venv/Scripts/python.exe scripts/10_generate_results.py
```

也可在 Jupyter 執行 `notebooks/08_v10_supplement.ipynb` 與 `notebooks/10_generate_results.ipynb`。設定 `BITCOIN_V10_OUTPUT` 可將補充分析寫到獨立目錄供驗收。10 整合讀取預設的 `results/v10_supplement`，先核對補充分析的輸入雜湊。檢定力採 200 次模擬與每次 499 次重抽樣，為耗時最長的步驟。
