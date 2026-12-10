"""檢查 10 正式研究結果的來源、報告與雙入口。"""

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


def test_research_results_replay(tmp_path, monkeypatch):
    if not (ROOT / "results/statistics/confidence_intervals.csv").exists():
        pytest.skip("沒有正式統計結果")
    left, right = tmp_path / "python", tmp_path / "notebook"
    subprocess.run([sys.executable, str(ROOT / "scripts/10_generate_results.py")],
                   cwd=ROOT, env={**os.environ, "BITCOIN_RESULTS_OUTPUT": str(left)},
                   check=True, timeout=120)
    monkeypatch.setenv("BITCOIN_RESULTS_OUTPUT", str(right))
    path = ROOT / "notebooks/10_generate_results.ipynb"
    client = NotebookClient(nbformat.read(path, as_version=4), kernel_name="bitcoin-test",
                            timeout=120, resources={"metadata": {"path": str(path.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    names = sorted(p.relative_to(left) for p in left.rglob("*") if p.is_file())
    assert len(names) == 11
    assert names == sorted(p.relative_to(right) for p in right.rglob("*") if p.is_file())
    for name in names:
        assert (left / name).read_bytes() == (right / name).read_bytes(), name
    summary = pd.read_csv(left / "tables/final_performance_summary.csv")
    formal = pd.read_csv(ROOT / "results/performance/performance_summary.csv")
    pd.testing.assert_frame_equal(summary[formal.columns], formal)
    experiments = pd.read_csv(left / "tables/experiment_summary.csv").set_index("experiment")
    if (ROOT / "results/v10_supplement/input_sha256.json").is_file():
        assert experiments.loc["E6", "status"] == "completed_descriptive"
        assert experiments.loc["檢定力", "status"] == "completed_simulation"
        assert experiments.loc["08c", "status"] == "正式完成"
    else:
        assert experiments.loc["E6", "status"] == "pending_matching_valuations"
        assert experiments.loc["檢定力", "status"] == "pending_simulation_design"
    with (ROOT / "results/data_quality/stage_10_consistency.csv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["output", "byte_identical"])
        writer.writerows((name.as_posix(), True) for name in names)
