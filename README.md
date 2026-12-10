# 比特幣納入台灣股票投資組合之風險分散效益

本研究檢驗台灣投資人持有元大台灣 50 ETF（0050）時，加入少量比特幣（BTC）是否降低投資組合波動。研究期間為 2020 年 1 月至 2026 年 11 月，共 362 個配對週，以新台幣計價。

## 研究設計

以 100% 0050 為基準，分別比較 BTC 目標權重為 3.1%、5.5% 與 10% 的組合。回測採月度再平衡並計入交易成本。0050 使用依證交所收盤價、股息及分割資料重建的總報酬序列，BTC 使用台北時間 13:30 前的 Kraken 成交價及估值前可得的央行匯率。

主要推論比較各策略的年化波動，並以 Sharpe 比率與最大回撤補充。B、C 與基準組的波動和 Sharpe 差異採配對區塊 Bootstrap，兩項假設各自進行 Holm 多重比較校正。

## 主要結果

| 策略 | BTC 權重 | 年化報酬 | 年化波動 | Sharpe 比率 | 最大回撤 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A，純 0050 | 0% | 25.85% | 22.58% | 1.069 | −33.93% |
| B | 3.1% | 26.84% | 22.39% | 1.112 | −34.21% |
| C | 5.5% | 27.58% | 22.34% | 1.140 | −34.44% |
| D | 10% | 28.91% | 22.49% | 1.179 | −34.87% |

0050 與 BTC 的週報酬相關係數為 **0.210**，低於理論分散門檻 **0.375**。扣除交易成本後，B、C 組相對基準的年化波動分別下降 **0.20、0.24 個百分點**，兩組差異皆未達統計顯著（Holm 調整後 p 值均為 0.464）。兩組 Sharpe 比率的差異也未達顯著，最大回撤則較基準組深。回撤以共同估值日收盤淨值衡量。

完整的信賴區間、子期間比較與敏感度分析見[研究成果摘要](results/research_results.md)。主要圖表包括[滾動相關](results/figures/10_rolling_correlation.png)、[回撤走勢](results/figures/10_drawdown.png)與[權重敏感度](results/figures/10_weight_sensitivity.png)。

## 資料與重跑

公開版收錄分析用[市場資料](data)、來源清冊、交易日驗證所需的證交所資料、[程式](scripts)與 [Notebook](notebooks)。以下指令可從儲存庫根目錄驗證隨附資料，並用現有結果表重新產生報告。指令以 Windows PowerShell 示範，依賴版本見 [requirements.lock.txt](requirements.lock.txt)。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe scripts/02_validate_data.py
.\.venv\Scripts\python.exe scripts/10_generate_results.py
```

若要從來源重新蒐集資料，下載階段需要完整的來源快照或重新擷取資料。資料欄位、估值規則、交易成本與統計方法見[資料字典](docs/data_dictionary.md)和[方法說明](docs/methodology.md)。

## 研究範圍

結果適用於本研究期間、0050 與 BTC，以及文中採用的估值、成本和再平衡假設。理論門檻與回測績效屬歷史樣本估計，配置比例的效果也會隨市場階段改變。
