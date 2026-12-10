"""驗證 06 成本守恆、估值日排程與雙入口。"""

import asyncio
import csv
import json
import os
from pathlib import Path
import subprocess
import sys

import nbformat
from nbclient import NotebookClient
import numpy as np
import pandas as pd
import pytest

from src.transaction_cost import self_financed_trade

ROOT = Path(__file__).resolve().parents[1]


def test_directional_costs_and_cash():
    fees = dict(stock_commission=0.001425, stock_sell_tax=0.001,
                btc_commission=0.001, btc_one_way_spread=0.001, fx_cost=0)
    positions, cash, trades, costs = self_financed_trade(
        [900_000, 100_000], 0, [0.95, 0.05], fees, 0.01)
    assert trades[0] > 0 > trades[1]
    assert costs["stock_sell_tax"] == 0
    assert costs["btc_spread"] == pytest.approx(-trades[1] * 0.001)
    assert cash >= 0
    assert positions.sum() + cash + sum(costs.values()) == pytest.approx(1_000_000, abs=0.01)
    _, _, trades, costs = self_financed_trade(
        [900_000, 100_000], 0, [0.80, 0.20], fees, 0.01)
    assert trades[0] < 0 < trades[1]
    assert costs["stock_sell_tax"] == pytest.approx(-trades[0] * 0.001)


def test_backtest_replay(tmp_path, monkeypatch):
    if not (ROOT / "data/processed/preprocessing_summary.json").exists():
        pytest.skip("沒有正式 03 快照")
    left, right = tmp_path / "python", tmp_path / "notebook"
    monkeypatch.setenv("BITCOIN_BACKTEST_PREVIEW", "0")
    subprocess.run([sys.executable, str(ROOT / "scripts/06_portfolio_backtest.py")],
                   cwd=ROOT, env={**os.environ, "BITCOIN_BACKTEST_OUTPUT": str(left)},
                   check=True, timeout=120)
    monkeypatch.setenv("BITCOIN_BACKTEST_OUTPUT", str(right))
    path = ROOT / "notebooks/06_portfolio_backtest.ipynb"
    client = NotebookClient(nbformat.read(path, as_version=4), kernel_name="bitcoin-test",
                            timeout=120, resources={"metadata": {"path": str(path.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    names = sorted(p.name for p in left.iterdir())
    assert len(names) == 12
    assert names == sorted(p.name for p in right.iterdir())
    for name in names:
        assert (left / name).read_bytes() == (right / name).read_bytes(), name
    assert json.loads((left / "backtest_summary.json").read_text(encoding="utf-8"))["mode"] == "formal"
    ledger = pd.read_csv(left / "rebalance_records.csv")
    assert np.allclose(ledger.pre_trade_nav - ledger.post_trade_nav, ledger.transaction_cost,
                       atol=0.01, rtol=0)
    prices = pd.read_csv(ROOT / "data/processed/aligned_daily_prices.csv")
    next_day = dict(zip(prices.date.iloc[:-1], prices.date.iloc[1:]))
    monthly = ledger.query("event == 'rebalance'")
    assert (monthly.signal_date.map(next_day) == monthly.date).all()
    assert (monthly.signal_date.str[:7] != monthly.date.str[:7]).all()
    weekly = pd.read_csv(left / "portfolio_weekly_returns.csv")
    for key in "ABCD":
        daily = pd.read_csv(left / f"strategy_{key}_daily.csv")
        assert (daily[["cash", "stock_value", "btc_value"]] >= 0).all().all()
        assert (weekly.loc[weekly.is_carried_forward, f"{key}_return"] == 0).all()
        assert (1 + weekly[f"{key}_return"]).prod() == pytest.approx(daily.portfolio_value.iloc[-1] / 1_000_000)
    with (ROOT / "results/data_quality/stage_06_consistency.csv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["output", "byte_identical"])
        writer.writerows((name, True) for name in names)
