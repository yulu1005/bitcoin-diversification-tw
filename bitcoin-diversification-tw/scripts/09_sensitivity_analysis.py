# %% [markdown]
# # 09 敏感度與穩健性分析
#
# 沿用正式 03、06 與共用績效函式。買入持有及零成本分別改變一個因素。
# 子期間沿用既有持倉，按週估值日切分，首期比較前一個共同估值。
# 本地市場缺口單獨報告。理論均值變異數曲線與歷史回測績效分開呈現。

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
from src.sensitivity import run_experiments

settings, _ = load_configuration(root)
backtest = root / "results/backtest"
processed = root / "data/processed"
metadata = backtest / "backtest_summary.json"
if json.loads(metadata.read_text(encoding="utf-8"))["mode"] != "formal":
    raise ValueError("09 必須使用正式 06 回測")
daily = processed / "aligned_daily_prices.csv"
weeks = processed / "aligned_weekly_prices.csv"
rates = processed / "weekly_returns.csv"
portfolio = backtest / "portfolio_weekly_returns.csv"
coverage = root / "results/data_quality/valuation_coverage.csv"
daily_sources = {name: backtest / f"strategy_{name}_daily.csv" for name in settings["portfolio"]["weights"]}

# %%
asset_returns = pd.read_csv(rates, parse_dates=["valuation_date"])
tables = run_experiments(pd.read_csv(daily, parse_dates=["date"]),
                         pd.read_csv(weeks, parse_dates=["valuation_date"]),
                         asset_returns, asset_returns, pd.read_csv(portfolio, parse_dates=["valuation_date"]),
                         {name: pd.read_csv(path, parse_dates=["date"]) for name, path in daily_sources.items()},
                         pd.read_csv(coverage), settings)
output = Path(os.environ.get("BITCOIN_SENSITIVITY_OUTPUT", root / "results/robustness"))
output.mkdir(parents=True, exist_ok=True)
for name, table in tables.items():
    table.to_csv(output / f"{name}.csv", index=False, encoding="utf-8")
(output / "input_sha256.json").write_text(json.dumps(
    {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
     for path in (daily, weeks, rates, portfolio, coverage, metadata, *daily_sources.values())},
    indent=2) + "\n", encoding="utf-8")

# %%
def save(axis, name):
    axis.figure.tight_layout()
    axis.figure.savefig(output / f"{name}.png", dpi=150)
    plt.close(axis.figure)


for field in ("annualized_volatility", "sharpe_ratio"):
    axis = tables["weight_sensitivity"].plot(x="btc_weight", y=field, marker="o", legend=False)
    axis.set(ylabel=field, xlabel="BTC weight")
    save(axis, f"weight_{field}")
for name, index, field in (
    ("subperiod_performance", "period", "annualized_volatility"),
    ("rebalancing_comparison", "scenario", "annualized_volatility"),
    ("cost_sensitivity", "scenario", "annualized_return"),
):
    axis = tables[name].pivot(index=index, columns="strategy", values=field).plot.bar(rot=0, ylabel=field)
    save(axis, name)

e6 = tables["data_source_comparison"].iloc[0]
figure, axis = plt.subplots(figsize=(8, 4))
axis.bar(["Cutoff minute", "Earlier bucket", "No verified trade"],
         [e6.cutoff_minute_positive_volume, e6.earlier_bucket_only, e6.no_verified_positive_volume])
axis.set(ylabel="Common valuation dates", title="MAX BTC/TWD data coverage")
save(axis, "data_source_coverage")
axis = tables["mean_variance_curve"].plot(x="annualized_volatility", y="annualized_arithmetic_return",
                                          legend=False, title="Theoretical mean-variance curve")
axis.set(ylabel="Annualized arithmetic return", xlabel="Annualized volatility")
save(axis, "mean_variance_curve")
print(tables["weight_sensitivity"].to_string(index=False))
print(tables["data_source_comparison"].to_string(index=False))
