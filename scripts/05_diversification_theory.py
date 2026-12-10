# %% [markdown]
# # 05 風險分散理論驗證
#
# 使用正式週報酬的樣本共變異數，估計全樣本與子期間的固定權重波動。
# 降波動區間採嚴格低於純 0050 的定義。最低變異數權重只供理論解釋。
# 本階段提供樣本估計，H1 信賴區間與統計推論留至 08。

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
from src.diversification import calculate

settings, _ = load_configuration(root)
source = root / "data/processed"
summary = source / "preprocessing_summary.json"
if json.loads(summary.read_text(encoding="utf-8"))["mode"] != "formal":
    raise ValueError("05 必須使用正式 03 週資料")
weekly = source / "weekly_returns.csv"
tables = calculate(pd.read_csv(weekly), settings)
output = Path(os.environ.get("BITCOIN_DIVERSIFICATION_OUTPUT", root / "results/diversification"))
output.mkdir(parents=True, exist_ok=True)
for name, frame in tables.items():
    frame.to_csv(output / f"{name}.csv", index=False, encoding="utf-8")
(output / "input_sha256.json").write_text(json.dumps(
    {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (weekly, summary)},
    indent=2) + "\n", encoding="utf-8")

# %% [markdown]
# ## 理論波動、相關性門檻與最小變異數權重

# %%
def save(axis, name):
    axis.figure.tight_layout()
    axis.figure.savefig(output / f"{name}.png", dpi=150)
    plt.close(axis.figure)


curve = tables["theoretical_weight_curve"]
full = curve.loc[curve.period == "full_sample"]
axis = full.plot(x="btc_weight", y="annualized_volatility", legend=False,
                 title="Theoretical portfolio volatility")
axis.axhline(full.iloc[0].annualized_volatility, color="gray", linestyle="--", label="0050 baseline")
selected = tables["configured_allocations"].query("period == 'full_sample'")
axis.scatter(selected.btc_weight, selected.annualized_volatility, label="Configured weights")
axis.set(xlabel="BTC weight", ylabel="Annualized volatility")
axis.legend()
save(axis, "theoretical_volatility")

periods = pd.concat([tables["diversification_condition"], tables["subperiod_diversification"]])
axis = periods.set_index("period")[["pearson", "correlation_threshold"]].plot.bar(
    rot=0, title="Observed correlation and diversification threshold")
save(axis, "correlation_threshold")
axis = periods.set_index("period").long_only_min_weight.plot.bar(
    rot=0, title="Long-only minimum-variance BTC weight")
save(axis, "minimum_variance_by_period")
print(tables["diversification_condition"].to_string(index=False))
print(selected.to_string(index=False))
