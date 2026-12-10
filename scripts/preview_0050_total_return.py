"""保存 0050 重建候選資料與獨立 02 驗收成果。"""

import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.stock_total_return import build_stock_total_return


def write_rows(output: Path, rows: list[dict], fields: list[str]):
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main():
    source = ROOT / "data/raw"
    preview = ROOT / "results/data_quality/0050_reconstruction"
    raw = preview / "raw"
    prices = build_stock_total_return(source / "stock")
    shutil.copytree(source, raw, dirs_exist_ok=True)
    write_rows(raw / "stock/0050_adjusted.csv", prices, ["date", "adjusted_close"])
    write_rows(preview / "reconstruction_trace.csv", prices, list(prices[0]))
    subprocess.run([sys.executable, str(ROOT / "scripts/02_validate_data.py")],
                   cwd=ROOT, check=True, env={**os.environ,
                   "BITCOIN_VALIDATION_RAW": str(raw),
                   "BITCOIN_VALIDATION_OUTPUT": str(preview / "02")})


if __name__ == "__main__":
    main()
