"""驗證 02 的品質閘門及雙入口輸出。"""

import asyncio
import csv
import json
import os
from pathlib import Path
import subprocess
import sys

import nbformat
from nbclient import NotebookClient
import pytest

from src.data_validator import utc_time

ROOT = Path(__file__).resolve().parents[1]


def test_utc_time_rejects_local_and_naive_values():
    assert utc_time("2025-06-18T05:30:00+00:00").hour == 5
    with pytest.raises(ValueError):
        utc_time("2025-06-18T13:30:00+08:00")
    with pytest.raises(ValueError):
        utc_time("2025-06-18T05:30:00")


def test_quality_report_replay(tmp_path, monkeypatch):
    if not (ROOT / "data/raw/stock/0050_prices.csv").is_file():
        pytest.skip("沒有 01 原始快照")
    script_output = tmp_path / "script"
    notebook_output = tmp_path / "notebook"
    monkeypatch.setenv("BITCOIN_VALIDATION_RAW", str(ROOT / "data/raw"))
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/02_validate_data.py")],
        check=True, cwd=ROOT, timeout=120,
        env={**os.environ, "BITCOIN_VALIDATION_OUTPUT": str(script_output)},
    )
    monkeypatch.setenv("BITCOIN_VALIDATION_OUTPUT", str(notebook_output))
    notebook = ROOT / "notebooks/02_validate_data.ipynb"
    client = NotebookClient(nbformat.read(notebook, as_version=4), kernel_name="bitcoin-test",
                            timeout=120, resources={"metadata": {"path": str(notebook.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    files = sorted(path.name for path in script_output.iterdir())
    assert len(files) == 8
    assert files == sorted(path.name for path in notebook_output.iterdir())
    for name in files:
        assert (script_output / name).read_bytes() == (notebook_output / name).read_bytes(), name
    summary = json.loads((script_output / "validation_summary.json").read_text(encoding="utf-8"))
    if len((ROOT / "data/raw/stock/0050_adjusted.csv").read_text(encoding="utf-8").splitlines()) == 1:
        assert not summary["stage_03_ready"]
        assert "adjusted.stock_session_coverage" in summary["blocking_checks"]
    report = ROOT / "results/data_quality/stage_02_consistency.csv"
    with report.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["output", "byte_identical"])
        writer.writerows((name, True) for name in files)
