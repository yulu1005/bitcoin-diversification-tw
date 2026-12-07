"""同一份正式快照的 04 雙入口驗收。"""

import asyncio
import csv
import os
from pathlib import Path
import subprocess
import sys

import nbformat
from nbclient import NotebookClient
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_asset_analysis_replay(tmp_path, monkeypatch):
    if not (ROOT / "data/processed/preprocessing_summary.json").exists():
        pytest.skip("沒有正式 03 快照")
    left, right = tmp_path / "python", tmp_path / "notebook"
    subprocess.run([sys.executable, str(ROOT / "scripts/04_asset_analysis.py")],
                   cwd=ROOT, env={**os.environ, "BITCOIN_ASSET_OUTPUT": str(left)},
                   check=True, timeout=120)
    monkeypatch.setenv("BITCOIN_ASSET_OUTPUT", str(right))
    path = ROOT / "notebooks/04_asset_analysis.ipynb"
    client = NotebookClient(nbformat.read(path, as_version=4), kernel_name="bitcoin-test",
                            timeout=120, resources={"metadata": {"path": str(path.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    names = sorted(p.name for p in left.iterdir())
    assert len(names) == 14
    assert names == sorted(p.name for p in right.iterdir())
    for name in names:
        assert (left / name).read_bytes() == (right / name).read_bytes(), name
    rolling = pd.read_csv(left / "rolling_correlation.csv")
    weekly = pd.read_csv(ROOT / "data/processed/weekly_returns.csv")
    assert rolling.pearson.iloc[:51].isna().all()
    assert rolling.pearson.iloc[-1] == pytest.approx(
        weekly.stock_return.tail(52).corr(weekly.btc_return.tail(52)))
    result = ROOT / "results/data_quality/stage_04_consistency.csv"
    with result.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["output", "byte_identical"])
        writer.writerows((name, True) for name in names)
