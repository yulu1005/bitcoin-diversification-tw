# %% [markdown]
# # 06 固定權重回測
#
# 預覽將 2019 年末共同估值日作為建倉日，初始成本計入首週淨報酬。
# 採設定中的候選費率。正式模式需要確認建倉口徑與費率。
# 0050 以含息指數比值更新部位價值，交易紀錄保存金額。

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
from src.portfolio import simulate

settings, _ = load_configuration(root)
source = root / "data/processed"
metadata = source / "preprocessing_summary.json"
if json.loads(metadata.read_text(encoding="utf-8"))["mode"] != "formal":
    raise ValueError("06 必須使用正式 03 資料")
preview = os.environ.get("BITCOIN_BACKTEST_PREVIEW") == "1"
formal = root / "results/backtest"
output = Path(os.environ.get("BITCOIN_BACKTEST_OUTPUT", formal / "preview" if preview else formal)).resolve()
config = settings["portfolio"]
fees = config["costs_candidate"] if preview else config.get("costs")
if not preview and (fees is None or config.get("entry_policy") != "baseline_cost_in_first_week"):
    raise ValueError("正式 06 須先確認建倉、首週成本及費率")
if preview and output == formal.resolve():
    raise ValueError("預覽須使用獨立目錄")
daily_path = source / "aligned_daily_prices.csv"
weekly_path = source / "aligned_weekly_prices.csv"
daily = pd.read_csv(daily_path, parse_dates=["date"])
weekly = pd.read_csv(weekly_path, parse_dates=["valuation_date"])

# %% [markdown]
# ## 逐日估值、月度交易、週淨報酬

# %%
tables = simulate(daily, weekly, settings, fees)
output.mkdir(parents=True, exist_ok=True)
for name, frame in tables.items():
    frame.to_csv(output / f"{name}.csv", index=False, encoding="utf-8")
ledger = tables["rebalance_records"]
summary = {
    "mode": "preview" if preview else "formal",
    "entry_date": str(daily.date.iloc[0].date()),
    "entry_policy": "baseline_cost_in_first_week",
    "weekly_rows": len(weekly),
    "fees": fees,
    "input_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in (daily_path, weekly_path, metadata)},
}
(output / "backtest_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

# %%
for field, title, name in (
    ("portfolio_value", "Daily portfolio NAV (TWD)", "daily_nav"),
    ("btc_weight", "Actual BTC weight", "btc_weight_drift"),
    ("cumulative_cost", "Cumulative transaction costs (TWD)", "cumulative_cost"),
):
    figure, axis = plt.subplots(figsize=(9, 4))
    for strategy in config["weights"]:
        frame = tables[f"strategy_{strategy}_daily"]
        axis.plot(frame.date, frame[field], label=strategy)
    axis.set_title(title)
    axis.legend()
    figure.tight_layout()
    figure.savefig(output / f"{name}.png", dpi=150)
    plt.close(figure)
figure, axis = plt.subplots(figsize=(7, 5))
for strategy, group in ledger.query("event == 'rebalance'").groupby("strategy"):
    axis.scatter(group.btc_weight_before, group.btc_weight_after, label=strategy, s=12)
axis.set(xlabel="BTC weight before", ylabel="BTC weight after", title="Monthly rebalance")
axis.legend()
figure.tight_layout()
figure.savefig(output / "rebalance_weights.png", dpi=150)
plt.close(figure)
print(json.dumps(summary, indent=2))
