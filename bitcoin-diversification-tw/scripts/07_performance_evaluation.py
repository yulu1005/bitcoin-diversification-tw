# %% [markdown]
# # 07 投資組合績效與風險評估
#
# 使用正式 06 週淨報酬、每日共同估值淨值與正式 03 固定定存週利率。
# CAGR 採實際經過日數除以 365.25，週波動與 Sharpe 使用 52 週尺度。
# 回撤從建倉前本金開始追蹤高點。台股共同估值時點界定回撤的觀察頻率。
# 本階段報告描述差異，假設檢定在 08 執行。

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

from src.config_loader import load_configuration
from src.metrics import evaluate

settings, _ = load_configuration(root)
backtest = root / "results/backtest"
metadata = backtest / "backtest_summary.json"
if json.loads(metadata.read_text(encoding="utf-8"))["mode"] != "formal":
    raise ValueError("07 必須使用正式 06 回測")
weeks = backtest / "portfolio_weekly_returns.csv"
rates = root / "data/processed/weekly_returns.csv"
daily = {name: backtest / f"strategy_{name}_daily.csv" for name in settings["portfolio"]["weights"]}
tables = evaluate(pd.read_csv(weeks), pd.read_csv(rates),
                  {name: pd.read_csv(path, parse_dates=["date"]) for name, path in daily.items()},
                  settings)
output = Path(os.environ.get("BITCOIN_PERFORMANCE_OUTPUT", root / "results/performance"))
output.mkdir(parents=True, exist_ok=True)
for name, table in tables.items():
    table.to_csv(output / f"{name}.csv", index=False, encoding="utf-8")
(output / "input_sha256.json").write_text(json.dumps(
    {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
     for path in (metadata, weeks, rates, *daily.values())}, indent=2) + "\n", encoding="utf-8")

# %% [markdown]
# ## 績效比較圖與共同估值回撤

# %%
def save(axis, name):
    axis.figure.tight_layout()
    axis.figure.savefig(output / f"{name}.png", dpi=150)
    plt.close(axis.figure)


summary = tables["performance_summary"].set_index("strategy")
for field, label in (
    ("annualized_volatility", "Annualized volatility"),
    ("max_drawdown_at_common_valuation", "Maximum drawdown at TWSE valuation times"),
    ("annualized_return", "Annualized return (CAGR)"),
    ("sharpe_ratio", "Annualized Sharpe ratio"),
):
    axis = summary[field].plot.bar(rot=0, ylabel=label, title=label, color="#287271")
    save(axis, field)

axis = tables["drawdown_series"].pivot(index="date", columns="strategy", values="drawdown").plot(
    figsize=(9, 4), title="Drawdown at common TWSE valuation times")
axis.set_ylabel("Drawdown")
save(axis, "drawdown_history")
figure, axis = plt.subplots(figsize=(6, 5))
for name, row in summary.iterrows():
    axis.scatter(row.annualized_volatility, row.annualized_return)
    axis.annotate(name, (row.annualized_volatility, row.annualized_return), xytext=(5, 5),
                  textcoords="offset points")
axis.set(xlabel="Annualized volatility", ylabel="Annualized return (CAGR)", title="Risk and return")
save(axis, "risk_return")
print(summary.to_string())
