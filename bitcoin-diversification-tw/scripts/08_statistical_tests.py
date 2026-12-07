# %% [markdown]
# # 08 配對 Bootstrap 統計檢定
#
# H2 使用對數變異數比，H3 使用年化 Sharpe 差，H1 報告門檻差及最低變異數權重。
# 依 V5 以 8 週 stationary bootstrap 為主設計，與 4／12 週及 8 週 circular 比較。
# 依使用者確認，以固定 8 週截尾 Bartlett HAC 計算原樣本與重抽樣的標準誤。
# 正式檢定力模擬仍須確認資料生成過程及效果量。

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
from src.statistical_tests import analyze

settings, _ = load_configuration(root)
base = root / "results/backtest"
metadata = base / "backtest_summary.json"
if json.loads(metadata.read_text(encoding="utf-8"))["mode"] != "formal":
    raise ValueError("08 須使用正式 06 回測")
assets = root / "data/processed/weekly_returns.csv"
portfolio = base / "portfolio_weekly_returns.csv"
paired = pd.read_csv(assets).merge(pd.read_csv(portfolio), on=["week_id", "valuation_date"],
                                 how="outer", validate="one_to_one").sort_values("week_id")
strategies = settings["portfolio"]["primary_comparisons"]
returns = paired[[f"{name}_return" for name in ["A", *strategies]]].to_numpy()
excess = returns - paired.risk_free_return.to_numpy()[:, None]

# %%
tables, distributions = analyze(paired[["stock_return", "btc_return"]].to_numpy(),
                                returns, excess, strategies, settings)
output = Path(os.environ.get("BITCOIN_STATISTICS_OUTPUT", root / "results/statistics"))
output.mkdir(parents=True, exist_ok=True)
for name, table in tables.items():
    table.to_csv(output / f"{name}.csv", index=False, encoding="utf-8")
(output / "input_sha256.json").write_text(json.dumps(
    {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
     for path in (assets, portfolio, metadata, root / "config/settings.yaml")}, indent=2) + "\n", encoding="utf-8")

# %%
def save(figure, name):
    figure.tight_layout()
    figure.savefig(output / f"{name}.png", dpi=150)
    plt.close(figure)


figure, axes = plt.subplots(2, 2, figsize=(8, 5))
for axis, (name, values) in zip(axes.flat, distributions.items(), strict=True):
    axis.hist(values, bins=45)
    axis.set_title(name)
save(figure, "bootstrap_statistics")

for metric, value, low, high, unit in (
    ("h2", "volatility_difference", "volatility_ci_low", "volatility_ci_high", "Annualized volatility difference"),
    ("h3", "estimate", "ci_low", "ci_high", "Annualized Sharpe difference"),
):
    table = tables[f"{metric}_test"]
    figure, axis = plt.subplots(figsize=(6, 3))
    axis.errorbar(table[value], table.strategy,
                  xerr=[table[value]-table[low], table[high]-table[value]], fmt="o")
    axis.axvline(0, color="gray", linestyle="--")
    axis.set_xlabel(unit)
    save(figure, f"{metric}_interval")

table = tables["bootstrap_sensitivity"].assign(
    design=lambda d: d.method + " " + d.block.astype(str),
    test=lambda d: d.hypothesis + " " + d.strategy)
axis = table.pivot(index="design", columns="test", values="holm_p").plot.bar(rot=15)
axis.axhline(settings["statistics"]["alpha"], color="gray", linestyle="--")
axis.set_ylabel("Holm-adjusted p")
save(axis.figure, "bootstrap_sensitivity")
print(tables["confidence_intervals"].to_string(index=False))
