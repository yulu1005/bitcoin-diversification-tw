"""核對正式績效指標與 Python／Notebook 一致性。"""

import asyncio
import csv
import os
from pathlib import Path
import subprocess
import sys

import nbformat
from nbclient import NotebookClient
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_performance_replay(tmp_path, monkeypatch):
    if not (ROOT / "results/backtest/backtest_summary.json").exists():
        pytest.skip("沒有正式 06 快照")
    left, right = tmp_path / "python", tmp_path / "notebook"
    subprocess.run([sys.executable, str(ROOT / "scripts/07_performance_evaluation.py")],
                   cwd=ROOT, env={**os.environ, "BITCOIN_PERFORMANCE_OUTPUT": str(left)},
                   check=True, timeout=120)
    monkeypatch.setenv("BITCOIN_PERFORMANCE_OUTPUT", str(right))
    path = ROOT / "notebooks/07_performance_evaluation.ipynb"
    client = NotebookClient(nbformat.read(path, as_version=4), kernel_name="bitcoin-test",
                            timeout=120, resources={"metadata": {"path": str(path.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    names = sorted(p.name for p in left.iterdir())
    assert len(names) == 11
    assert names == sorted(p.name for p in right.iterdir())
    for name in names:
        assert (left / name).read_bytes() == (right / name).read_bytes(), name
    result = pd.read_csv(left / "performance_summary.csv").set_index("strategy")
    daily = pd.read_csv(ROOT / "results/backtest/strategy_A_daily.csv")
    weekly = pd.read_csv(ROOT / "results/backtest/portfolio_weekly_returns.csv")
    rates = pd.read_csv(ROOT / "data/processed/weekly_returns.csv").set_index("week_id")
    excess = (weekly.set_index("week_id").A_return - rates.risk_free_return).to_numpy()
    assert result.loc["A", "sharpe_ratio"] == pytest.approx(excess.mean() / excess.std(ddof=1) * np.sqrt(52))
    wealth = np.r_[1_000_000, daily.portfolio_value]
    assert result.loc["A", "max_drawdown_at_common_valuation"] == pytest.approx(
        (wealth / np.maximum.accumulate(wealth) - 1).min())
    assert result.loc["A", "cumulative_cost_twd"] == pytest.approx(daily.transaction_cost.sum())
    with (ROOT / "results/data_quality/stage_07_consistency.csv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["output", "byte_identical"])
        writer.writerows((name, True) for name in names)
