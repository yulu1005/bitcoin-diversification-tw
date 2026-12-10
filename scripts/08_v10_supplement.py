# %% [markdown]
# # V10 補充實驗
#
# 沿用正式快照，執行 08c 與 E6，並模擬 H2 檢定力。每項都留下輸入雜湊。

# %%
import hashlib
import json
import os
from pathlib import Path
import sys

import pandas as pd

origin = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
root = next(path for path in (origin, *origin.parents) if (path / "config/settings.yaml").is_file())
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from src.config_loader import load_configuration
from src.v10_supplement import estimate_power, local_premium, settings_sensitivity

settings, _ = load_configuration(root)
sources = {
    "settings": root / "config/settings.yaml",
    "assets": root / "data/processed/weekly_returns.csv",
    "portfolios": root / "results/backtest/portfolio_weekly_returns.csv",
    "backtest": root / "results/backtest/backtest_summary.json",
    "daily": root / "data/processed/aligned_daily_prices.csv",
    "max": root / "data/raw/crypto/btc_twd_prices.csv",
    "coverage": root / "results/data_quality/valuation_coverage.csv",
}
if json.loads(sources["backtest"].read_text(encoding="utf-8"))["mode"] != "formal":
    raise ValueError("V10 補充實驗須使用正式回測")
strategies = settings["portfolio"]["primary_comparisons"]
portfolio_columns = ["week_id", "valuation_date", *(f"{key}_return" for key in ["A", *strategies])]
paired = pd.read_csv(sources["assets"]).merge(
    pd.read_csv(sources["portfolios"], usecols=portfolio_columns), on=["week_id", "valuation_date"],
    how="outer", validate="one_to_one", indicator=True,
).sort_values("week_id")
if not paired["_merge"].eq("both").all():
    raise ValueError("資產報酬與回測的週日期不一致")

# %%
output = Path(os.environ.get("BITCOIN_V10_OUTPUT", root / "results/v10_supplement"))
output.mkdir(parents=True, exist_ok=True)
h1, inference = settings_sensitivity(paired, strategies, settings)
h1.to_csv(output / "settings_h1.csv", index=False)
inference.to_csv(output / "settings_inference.csv", index=False)
premium, summary = local_premium(
    pd.read_csv(sources["daily"]), pd.read_csv(sources["max"]), pd.read_csv(sources["coverage"]),
)
premium.to_csv(output / "local_premium_daily.csv", index=False)
summary.to_csv(output / "local_premium_summary.csv", index=False)
print(summary.to_string(index=False), flush=True)

# %%
power = estimate_power(paired, strategies, settings)
power.to_csv(output / "power_analysis.csv", index=False)
(output / "input_sha256.json").write_text(json.dumps(
    {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
     for path in sources.values()}, indent=2,
) + "\n", encoding="utf-8")
print(power.loc[power.scenario.eq("observed_effect")].to_string(index=False))
