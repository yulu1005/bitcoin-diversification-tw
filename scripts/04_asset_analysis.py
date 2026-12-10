# %% [markdown]
# # 04 資產特性分析
#
# 使用正式 03 日週資料檢查 0050 與 BTC 的波動、共變動及極端週。
# 全樣本與子期間年化採 52 週。回撤以共同估值日及期初基準計算。
# 壓力期先按最差固定筆數產出描述性結果，區塊重抽樣保留資產配對。

# %%
import hashlib
import json
import os
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

origin = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
root = next(path for path in (origin, *origin.parents) if (path / "config/settings.yaml").is_file())
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from src.asset_analysis import analyze
from src.config_loader import load_configuration

settings, _ = load_configuration(root)
source = root / "data/processed"
summary_path = source / "preprocessing_summary.json"
if json.loads(summary_path.read_text(encoding="utf-8"))["mode"] != "formal":
    raise ValueError("04 必須使用正式 03 資料")
weekly = pd.read_csv(source / "weekly_returns.csv", parse_dates=["valuation_date"])
daily = pd.read_csv(source / "daily_returns.csv", parse_dates=["date"])
tables = analyze(weekly, daily, settings)
output = Path(os.environ.get("BITCOIN_ASSET_OUTPUT", root / "results/asset_analysis"))
output.mkdir(parents=True, exist_ok=True)
for name, frame in tables.items():
    frame.to_csv(output / f"{name}.csv", index=False, encoding="utf-8")
files = ["weekly_returns.csv", "daily_returns.csv", "preprocessing_summary.json"]
(output / "input_sha256.json").write_text(json.dumps(
    {name: hashlib.sha256((source / name).read_bytes()).hexdigest() for name in files},
    indent=2) + "\n", encoding="utf-8")

# %% [markdown]
# ## 圖表
#
# 累積報酬以每週報酬連乘，相關性視窗為完整的 52 週。
# 壓力週以 0050 報酬排名選出，結果用於描述資產特性。

# %%
def save(figure, name):
    figure.tight_layout()
    figure.savefig(output / f"{name}.png", dpi=150)
    plt.close(figure)


returns = weekly.set_index("valuation_date")[["stock_return", "btc_return"]]
returns.columns = ["0050", "BTC"]
axis = ((1 + returns).cumprod() - 1).plot(figsize=(9, 4), title="Cumulative weekly returns (TWD)")
axis.set_ylabel("Cumulative return")
save(axis.figure, "cumulative_returns")

figure, axes = plt.subplots(1, 2, figsize=(9, 4), sharex=True)
for axis, asset in zip(axes, returns.columns, strict=True):
    axis.hist(returns[asset], bins=25, color="#287271")
    axis.set(title=asset, xlabel="Weekly return", ylabel="Weeks")
save(figure, "return_distributions")

figure, axis = plt.subplots(figsize=(6, 5))
axis.scatter(returns["0050"], returns["BTC"], s=13, alpha=0.55)
axis.set(xlabel="0050 weekly return", ylabel="BTC weekly return", title="Paired weekly returns")
save(figure, "return_scatter")

axis = tables["rolling_correlation"].set_index("valuation_date").pearson.plot(
    figsize=(9, 4), title=f'{settings["research"]["rolling_weeks"]}-week rolling Pearson correlation')
axis.axhline(0, color="gray", linewidth=0.8)
axis.set_ylim(-1, 1)
save(axis.figure, "rolling_correlation")

subperiod = tables["subperiod_asset_summary"]
axis = subperiod.pivot(index="period", columns="asset", values="annualized_volatility").plot.bar(
    rot=0, title="Annualized volatility by period")
save(axis.figure, "subperiod_volatility")
axis = subperiod.drop_duplicates("period").set_index("period").pearson.plot.bar(
    rot=0, title="Pearson correlation by period", color="#287271")
axis.set_ylim(-1, 1)
save(axis.figure, "subperiod_correlation")
print(tables["asset_summary"].to_string(index=False))
print(tables["stress_period_analysis"].to_string(index=False))
