"""驗證索引、檢定方向及 08 正式雙入口。"""

import asyncio
import csv
import os
from pathlib import Path
import subprocess
import sys

import nbformat
from nbclient import NotebookClient
import numpy as np
import pytest

from src.bootstrap import paired_indices
from src.statistical_tests import effect_influence

ROOT = Path(__file__).resolve().parents[1]


def test_circular_blocks_and_direction():
    draws = paired_indices(np.random.default_rng(42), 12, 4, 3, "circular").reshape(4, 4, 3)
    assert ((np.diff(draws, axis=-1) % 12) == 1).all()
    sample = np.arange(1.0, 13.0)
    paired = np.column_stack([sample, sample * 0.5])[None]
    variance, _ = effect_influence(paired, "H2", 52)
    sharpe, _ = effect_influence(paired, "H3", 52)
    assert variance[0, 0] == pytest.approx(np.log(0.25))
    assert sharpe[0, 0] == pytest.approx(0)


def test_statistical_replay(tmp_path, monkeypatch):
    if not (ROOT / "results/backtest/backtest_summary.json").exists():
        pytest.skip("沒有正式回測資料")
    left, right = tmp_path / "python", tmp_path / "notebook"
    subprocess.run([sys.executable, str(ROOT / "scripts/08_statistical_tests.py")],
                   cwd=ROOT, env={**os.environ, "BITCOIN_STATISTICS_OUTPUT": str(left)},
                   check=True, timeout=150)
    monkeypatch.setenv("BITCOIN_STATISTICS_OUTPUT", str(right))
    path = ROOT / "notebooks/08_statistical_tests.ipynb"
    client = NotebookClient(nbformat.read(path, as_version=4), kernel_name="bitcoin-test",
                            timeout=150, resources={"metadata": {"path": str(path.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    names = sorted(p.name for p in left.iterdir())
    assert len(names) == 11
    assert names == sorted(p.name for p in right.iterdir())
    for name in names:
        assert (left / name).read_bytes() == (right / name).read_bytes(), name
    with (left / "confidence_intervals.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 4
    assert all(row["verdict_status"] == "formal" and row["valid_draws"] == "10000" and
               float(row["holm_p"]) >= float(row["p_value"]) for row in rows)
    with (ROOT / "results/data_quality/stage_08_consistency.csv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["output", "byte_identical"])
        writer.writerows((name, True) for name in names)
