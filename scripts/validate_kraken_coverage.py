"""抽驗或逐日驗證 Kraken XBT/USD 估值前成交，輸出獨立候選報告。"""

import argparse
import csv
import logging
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config_loader import load_configuration
from src.data_loader import Snapshot, SourceUnavailable
from src.kraken_trades import KrakenTrades


def main() -> None:
    """從既有 0050 交易日重建待驗證清單，按已存快照無網路重播。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--pilot", action="store_true", help="只試每月第一及最後一個交易日")
    args = parser.parse_args()
    settings, sources = load_configuration(ROOT)
    research = settings["research"]
    config = sources["btc_usd"]["kraken"]
    snapshot = Snapshot(ROOT / "data/metadata/http_snapshots/kraken_coverage", args.fetch,
                        {**settings["download"], "delay_seconds": 0, "attempts": 1})
    with (ROOT / "data/raw/stock/0050_prices.csv").open(encoding="utf-8", newline="") as stream:
        days = sorted({date.fromisoformat(row["date"]) for row in csv.DictReader(stream)})
    groups = {}
    for day in days:
        groups.setdefault((day.year, day.month), []).append(day)
    pilot_days = sorted({day for group in groups.values() for day in (group[0], group[-1])})
    all_days = pilot_days if args.pilot else pilot_days + sorted(set(days) - set(pilot_days))

    client = KrakenTrades(snapshot, config)

    suffix = "pilot" if args.pilot else "coverage"
    report = ROOT / f"results/data_quality/kraken_candidate_{suffix}.csv"
    logging.basicConfig(filename=ROOT / f"logs/kraken_{suffix}.log",
                        level=logging.INFO, encoding="utf-8")
    counts = {}
    with report.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["date", "cutoff_utc", "status", "last_trade_epoch_utc",
                         "seconds_before_cutoff", "price_usd", "pages", "error"])
        for index, day in enumerate(all_days, 1):
            cutoff = datetime.combine(
                day, datetime.strptime(research["valuation_time"], "%H:%M").time(),
                tzinfo=ZoneInfo(research["timezone"]),
            ).astimezone(timezone.utc)
            try:
                record = client.at_cutoff(cutoff)
            except (SourceUnavailable, ValueError, KeyError, TypeError) as error:
                record = ("query_failed", "", "", "", "", str(error))
            writer.writerow((day, cutoff.isoformat(), *record))
            stream.flush()
            counts[record[0]] = counts.get(record[0], 0) + 1
            if index % 25 == 0 or index == len(all_days):
                print(f"Kraken {index}/{len(all_days)} {counts}", flush=True)
    print(report)


if __name__ == "__main__":
    main()
