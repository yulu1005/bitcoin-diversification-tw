"""核對 03 閘門與候選資料雙入口執行。"""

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

from src.preprocessing import require_validated_inputs

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "results/data_quality/0050_reconstruction"


def test_blocked_quality_summary_prevents_preprocessing(tmp_path):
    report = tmp_path / "validation_summary.json"
    report.write_text(json.dumps({"stage_03_ready": False, "blocking_checks": ["adjusted.observations"]}),
                      encoding="utf-8")
    with pytest.raises(ValueError, match="adjusted.observations"):
        require_validated_inputs(tmp_path, report)


@pytest.mark.parametrize(
    "number,script,env_name,options",
    [
        ("02", "validate_data", "BITCOIN_VALIDATION_OUTPUT",
         {"BITCOIN_VALIDATION_RAW": str(CANDIDATE / "raw")}),
        ("03", "preprocess_data", "BITCOIN_PREPROCESS_OUTPUT", {"BITCOIN_PREPROCESS_PREVIEW": "1"}),
        ("03", "preprocess_data", "BITCOIN_PREPROCESS_OUTPUT", {"BITCOIN_PREPROCESS_PREVIEW": "0"}),
    ],
)
def test_preprocess_entrypoints(tmp_path, monkeypatch, number, script, env_name, options):
    formal = options.get("BITCOIN_PREPROCESS_PREVIEW") == "0"
    if formal:
        summary = ROOT / "results/data_quality/validation_summary.json"
        if not summary.is_file():
            pytest.skip("尚未執行正式 02")
        assert json.loads(summary.read_text(encoding="utf-8"))["stage_03_ready"]
    if not formal and not (CANDIDATE / "02/validation_summary.json").is_file():
        pytest.skip("沒有 0050 重建候選快照")
    left, right = tmp_path / "python", tmp_path / "notebook"
    for key, value in options.items():
        monkeypatch.setenv(key, value)
    subprocess.run([sys.executable, str(ROOT / f"scripts/{number}_{script}.py")],
                   cwd=ROOT, env={**os.environ, env_name: str(left)}, check=True, timeout=120)
    monkeypatch.setenv(env_name, str(right))
    notebook = ROOT / f"notebooks/{number}_{script}.ipynb"
    client = NotebookClient(nbformat.read(notebook, as_version=4), kernel_name="bitcoin-test",
                            timeout=120, resources={"metadata": {"path": str(notebook.parent)}})
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(client.async_execute())
    files = sorted(path.name for path in left.iterdir())
    assert len(files) == (8 if number == "02" else 6)
    assert files == sorted(path.name for path in right.iterdir())
    for name in files:
        assert (left / name).read_bytes() == (right / name).read_bytes(), name
    if number == "03":
        with (left / "weekly_returns.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert rows
        if formal:
            assert all(row["risk_free_return"] == row["fixed_weekly_return"] for row in rows)
            assert any(row["is_partial"] == "True" for row in rows)
        else:
            assert all(row["risk_free_return"] == "" for row in rows)
        assert all(row["fixed_weekly_return"] and row["floating_weekly_return"] for row in rows)
        assert all(float(row["stock_return"]) == float(row["btc_return"]) == 0
                   for row in rows if row["is_carried_forward"] == "True")
    report = (ROOT / "results/data_quality/stage_03_consistency.csv" if formal
              else CANDIDATE / f"{number}_candidate_consistency.csv")
    with report.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["output", "byte_identical"])
        writer.writerows((name, True) for name in files)
