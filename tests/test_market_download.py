"""驗證交易桶估值截止時間與已保存市場快照的雙入口一致性。"""

import asyncio
import csv
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import nbformat
import pytest
from nbclient import NotebookClient

from src.market_download import parse_candles

ROOT = Path(__file__).resolve().parents[1]


def test_complete_candles_only():
    cutoff = datetime(2025, 6, 18, 5, 30, tzinfo=timezone.utc)
    before = cutoff - timedelta(minutes=1)
    synthetic = [
        [int(cutoff.timestamp()), 100, 102, 101, 102, 1],
        [int(before.timestamp()), 99, 102, 100, 101, 0],
    ]
    [row] = parse_candles(json.dumps(synthetic).encode(), "2025-06-18", cutoff, before, 60, True)
    assert row[2:4] == [before.isoformat(), cutoff.isoformat()]
    assert row[-2:] == [101, 0]


def test_download_replay(tmp_path, monkeypatch):
    profile = os.environ.get("BITCOIN_TEST_DOWNLOAD_PROFILE", "probe")
    snapshot = ROOT / f"data/metadata/http_snapshots/{profile}"
    if not (snapshot / "stock").exists():
        pytest.skip("工作區沒有已封存的真實市場快照")
    script = ROOT / "scripts/01_download_data.py"
    notebook = ROOT / "notebooks/01_download_data.ipynb"
    python_output = tmp_path / "python"
    notebook_output = tmp_path / "notebook"
    monkeypatch.setenv("BITCOIN_FETCH", "0")
    monkeypatch.setenv("BITCOIN_DOWNLOAD_PROFILE", profile)
    monkeypatch.setenv("BITCOIN_DOWNLOAD_SNAPSHOT", str(snapshot))
    subprocess.run([sys.executable, str(script)], check=True, cwd=ROOT, timeout=180,
                   env={**os.environ, "BITCOIN_DOWNLOAD_OUTPUT": str(python_output)})
    monkeypatch.setenv("BITCOIN_DOWNLOAD_OUTPUT", str(notebook_output))
    client = NotebookClient(nbformat.read(notebook, as_version=4), timeout=180,
                            kernel_name="bitcoin-test", resources={"metadata": {"path": str(notebook.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    results = []
    paths = sorted(path.relative_to(python_output) for path in python_output.rglob("*.csv"))
    assert paths and paths == sorted(path.relative_to(notebook_output) for path in notebook_output.rglob("*.csv"))
    for path in paths:
        left = (python_output / path).read_bytes()
        right = (notebook_output / path).read_bytes()
        assert left == right, path
        results.append((profile, path.as_posix(), "csv", True))
    for image in sorted(python_output.rglob("*.png")):
        path = image.relative_to(python_output)
        assert image.read_bytes() == (notebook_output / path).read_bytes(), path
        results.append((profile, path.as_posix(), "png", True))
    with (ROOT / f"results/data_quality/stage_01_{profile}_consistency.csv").open(
        "w", encoding="utf-8", newline=""
    ) as report:
        writer = csv.writer(report)
        writer.writerow(["profile", "output", "format", "byte_identical"])
        writer.writerows(results)
