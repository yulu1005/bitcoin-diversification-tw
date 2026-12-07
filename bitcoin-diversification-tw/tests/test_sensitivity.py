"""檢查 09 對照實驗與雙入口結果。"""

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


def test_sensitivity_replay(tmp_path, monkeypatch):
    if not (ROOT / "results/backtest/backtest_summary.json").exists():
        pytest.skip("沒有正式 06 快照")
    left, right = tmp_path / "python", tmp_path / "notebook"
    subprocess.run([sys.executable, str(ROOT / "scripts/09_sensitivity_analysis.py")],
                   cwd=ROOT, env={**os.environ, "BITCOIN_SENSITIVITY_OUTPUT": str(left)},
                   check=True, timeout=120)
    monkeypatch.setenv("BITCOIN_SENSITIVITY_OUTPUT", str(right))
    path = ROOT / "notebooks/09_sensitivity_analysis.ipynb"
    client = NotebookClient(nbformat.read(path, as_version=4), kernel_name="bitcoin-test",
                            timeout=120, resources={"metadata": {"path": str(path.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    names = sorted(p.name for p in left.iterdir())
    assert len(names) == 15
    assert names == sorted(p.name for p in right.iterdir())
    for name in names:
        assert (left / name).read_bytes() == (right / name).read_bytes(), name
    costs = pd.read_csv(left / "cost_sensitivity.csv")
    hold = pd.read_csv(left / "rebalancing_comparison.csv").query("scenario == 'buy_and_hold'")
    entries = pd.read_csv(ROOT / "results/backtest/rebalance_records.csv").query("event == 'entry'")
    assert hold.set_index("strategy").cumulative_cost_twd.to_dict() == pytest.approx(
        entries.set_index("strategy").transaction_cost.to_dict())
    assert (costs.query("scenario == 'without_cost'").cumulative_cost_twd == 0).all()
    grid = pd.read_csv(left / "weight_sensitivity.csv")
    for name in ("A", "B", "C", "D"):
        base = costs.query("scenario == 'with_cost'").set_index("strategy").loc[name]
        matched = grid[grid.btc_weight == base.btc_weight].iloc[0]
        assert matched.annualized_volatility == pytest.approx(base.annualized_volatility)
    with (ROOT / "results/data_quality/stage_09_consistency.csv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["output", "byte_identical"])
        writer.writerows((name, True) for name in names)
