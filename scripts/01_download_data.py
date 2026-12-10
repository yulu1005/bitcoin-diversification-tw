# %% [markdown]
# # 01 市場資料蒐集
#
# 對應研究計畫書 V5 §5.1–5.3，提供 RQ1–RQ3 所需的市場資料。
# 讀取 YAML，保存原始回應和下載清冊，輸出各來源資料表與估值覆蓋。
# Kraken BTC/USD 僅採 13:30 前最近一筆且與截止相距不超過設定門檻的成交。MAX 保留原始分鐘桶。
# 正式回放以同一快照重現，抽查範圍只用於開發與來源驗證。

# %%
import logging
import os
import sys
from datetime import date
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

start_path = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
root = next(path for path in (start_path, *start_path.parents) if (path / "config/settings.yaml").is_file())
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from src.config_loader import load_configuration
from src.data_loader import Snapshot
from src.kraken_trades import KrakenTrades
from src.market_download import OUTPUTS, collect

# %% [markdown]
# ## 下載或重播快照
#
# BITCOIN_FETCH=1 允許查詢新頁面。未提供時只讀快照。
# BITCOIN_DOWNLOAD_PROFILE=probe 選取設定中的抽查期間。
# 憑證及權限錯誤寫入下載報告。

# %%
settings, sources = load_configuration(root)
probe = os.environ.get("BITCOIN_DOWNLOAD_PROFILE") == "probe"
research = settings["research"]
options = settings["download"]
start, end = map(date.fromisoformat, options["probe_range"] if probe else
                 (research["raw_start_candidate"], research["end"]))
base = Path(os.environ.get("BITCOIN_DOWNLOAD_OUTPUT", root))
default_snapshot = root / "data/metadata/http_snapshots" / ("probe" if probe else "research")
snapshot = Snapshot(Path(os.environ.get("BITCOIN_DOWNLOAD_SNAPSHOT", default_snapshot)),
                    os.environ.get("BITCOIN_FETCH") == "1", options)
kraken_path = Path(os.environ.get("BITCOIN_KRAKEN_SNAPSHOT", root / "data/metadata/http_snapshots/kraken_coverage"))
kraken_snapshot = Snapshot(kraken_path, snapshot.fetch,
                           {**options, "delay_seconds": 0, "attempts": 1})
kraken = KrakenTrades(kraken_snapshot, sources["btc_usd"]["kraken"])
rate_path = Path(os.environ.get("BITCOIN_RATE_SNAPSHOT", root / "data/metadata/http_snapshots/cbc_rate_history"))
rate_snapshot = Snapshot(rate_path, snapshot.fetch, options)
(base / "logs").mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=base / "logs/01_download_data.log", level=logging.INFO, encoding="utf-8", force=True)
frames, reports = collect(snapshot, settings, sources, start, end, kraken=kraken, rate_snapshot=rate_snapshot, probe=probe,
                          token=os.environ.get("FINMIND_TOKEN", ""))

# %% [markdown]
# ## 保存資料、來源與覆蓋檢查
#
# 原始收盤、還原價、公司行動與原始分鐘桶分開保存。
# 下圖僅顯示原始價格樣本。空表保留欄位，缺口由來源報告揭露。

# %%
def save(frame: pd.DataFrame, path: str) -> None:
    target = base / path
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False, encoding="utf-8")


profile = "probe" if probe else "research"
if probe and "BITCOIN_DOWNLOAD_OUTPUT" not in os.environ:
    base = root / "results/data_quality/stage_01_probe"
for name, (path, _) in OUTPUTS.items():
    frame = frames[name]
    save(frame, f"data/raw/{path}")
    print(f"{name}: {len(frame)} 筆，欄位 {list(frame.columns)}")
    if not frame.empty:
        print(frame.head().to_string(index=False))
        print(frame.tail().to_string(index=False))

records = [
    dict(record, snapshot_path=cache.directory.relative_to(root).as_posix()
         if cache.directory.is_relative_to(root) else str(cache.directory))
    for cache in (snapshot, kraken_snapshot, rate_snapshot)
    for record in cache.records
]
save(pd.DataFrame(sorted(records, key=lambda row: (row["source"], row["url"])), columns=["source", "snapshot_path", "response_key", "url", "request_json", "status",
                                            "retrieved_at", "sha256", "error"]),
     "data/metadata/download_manifest.csv")
save(pd.DataFrame(reports), "results/data_quality/source_availability.csv")
save(frames["valuation_coverage"], "results/data_quality/valuation_coverage.csv")
save(frames["stock_month_coverage"], "results/data_quality/stock_month_coverage.csv")

# %%
series = []
for name in ("stock", "btc_usd", "btc_twd"):
    table = frames[name]
    if not table.empty:
        prices = table.rename(columns={"price_usd": "close"}) if name == "btc_usd" else table
        series.append(prices.assign(source=name)[["source", "date", "close"]])
if series:
    chart = pd.concat(series, ignore_index=True)
    save(chart, "results/figures/01_source_chart_data.csv")
    figure, axes = plt.subplots(len(series), 1, squeeze=False, figsize=(10, 3 * len(series)))
    for axis, (source, group) in zip(axes.ravel(), chart.groupby("source", sort=False), strict=True):
        axis.plot(pd.to_datetime(group.date), group.close)
        axis.set_title(source)
        axis.set_ylabel("Source close")
    figure.tight_layout()
    figure.savefig(base / "results/figures/01_source_prices.png", dpi=150)
    plt.close(figure)

print(pd.DataFrame(reports).to_string(index=False))
logging.info("完成 %s 來源輸出。市場資料覆蓋請見來源及估值報告。", profile)
