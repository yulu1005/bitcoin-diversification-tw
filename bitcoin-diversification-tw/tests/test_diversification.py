"""驗證 V5 理論示例、退化情況與雙入口。"""

import asyncio
import csv
import os
from pathlib import Path
import subprocess
import sys

import nbformat
from nbclient import NotebookClient
import pytest

from src.diversification import evaluate_covariance

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("stock,btc,rho,example,optimum", [
    (0.20, 0.70, 0.10, [19.72, 19.66, 19.95], 5.18),
    (0.22, 0.60, 0.25, [21.86, 21.85, 22.08], 4.50),
    (0.22, 0.60, 0.35, [22.04, 22.16, 22.61], 0.70),
    (0.20, 0.55, 0.39, [20.11, 20.27, 20.77], 0),
])
def test_v5_example(stock, btc, rho, example, optimum):
    result, curve = evaluate_covariance(stock**2, btc**2, rho * stock * btc, [0.031, 0.055, 0.1])
    assert (curve.annualized_volatility * 100).round(2).tolist() == example
    assert round(result["long_only_min_weight"] * 100, 2) == optimum


def test_strict_boundary_and_zero_volatility():
    details, curve = evaluate_covariance(1, 3, 0, [0, 0.49, 0.5, 1])
    assert details["effective_upper"] == 0.5
    assert curve.reduces_volatility.tolist() == [False, True, False, False]
    details, curve = evaluate_covariance(1, 0, 0, [0, 1])
    assert details["effective_upper_inclusive"]
    assert curve.reduces_volatility.tolist() == [False, True]
    details, curve = evaluate_covariance(1, 1, 1, [0, 0.5, 1])
    assert details["flat_minimum"]
    assert curve.annualized_volatility.tolist() == [1, 1, 1]


def test_diversification_replay(tmp_path, monkeypatch):
    if not (ROOT / "data/processed/preprocessing_summary.json").exists():
        pytest.skip("沒有正式 03 快照")
    left, right = tmp_path / "python", tmp_path / "notebook"
    subprocess.run([sys.executable, str(ROOT / "scripts/05_diversification_theory.py")],
                   cwd=ROOT, env={**os.environ, "BITCOIN_DIVERSIFICATION_OUTPUT": str(left)},
                   check=True, timeout=120)
    monkeypatch.setenv("BITCOIN_DIVERSIFICATION_OUTPUT", str(right))
    path = ROOT / "notebooks/05_diversification_theory.ipynb"
    client = NotebookClient(nbformat.read(path, as_version=4), kernel_name="bitcoin-test",
                            timeout=120, resources={"metadata": {"path": str(path.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    names = sorted(p.name for p in left.iterdir())
    assert len(names) == 9
    assert names == sorted(p.name for p in right.iterdir())
    for name in names:
        assert (left / name).read_bytes() == (right / name).read_bytes(), name
    with (ROOT / "results/data_quality/stage_05_consistency.csv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["output", "byte_identical"])
        writer.writerows((name, True) for name in names)
