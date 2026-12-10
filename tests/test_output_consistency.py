"""驗證配對程式內容與 00 初始化的實際輸出。"""

import asyncio
import csv
import os
import shutil
import subprocess
import sys
from math import isclose
from pathlib import Path

import jupytext
import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]


def test_paired_sources():
    scripts = sorted((ROOT / "scripts").glob("[0-9][0-9]_*.py"))
    notebooks = sorted((ROOT / "notebooks").glob("[0-9][0-9]_*.ipynb"))
    assert len(scripts) == 12
    assert [path.stem for path in scripts] == [path.stem for path in notebooks]
    for script, notebook in zip(scripts, notebooks, strict=True):
        text = jupytext.read(script)
        ipynb = nbformat.read(notebook, as_version=4)
        assert [(c.cell_type, c.source.rstrip()) for c in text.cells] == [
            (c.cell_type, c.source.rstrip()) for c in ipynb.cells
        ], script.name


def values_match(left: str, right: str) -> bool:
    try:
        return isclose(float(left), float(right), rel_tol=1e-10, abs_tol=1e-12)
    except ValueError:
        return left == right


def test_setup_outputs(tmp_path, monkeypatch):
    stage = "00_setup_project"
    python_report = tmp_path / "python/setup_report.csv"
    notebook_report = tmp_path / "notebook/setup_report.csv"
    report = ROOT / "results/data_quality/output_consistency_report.csv"
    fields = ["stage", "python_output", "notebook_output", "row_count_match",
              "column_match", "numeric_values_match", "plot_data_match",
              "validation_status", "error_message"]
    result = dict.fromkeys(fields, "not_checked")
    result.update(stage=stage, python_output=str(python_report),
                  notebook_output=str(notebook_report), plot_data_match="not_applicable",
                  validation_status="failed", error_message="")
    try:
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / f"{stage}.py")],
            check=True, cwd=ROOT, timeout=120,
            env={**os.environ, "BITCOIN_SETUP_OUTPUT": str(python_report.parent)},
        )
        monkeypatch.setenv("BITCOIN_SETUP_OUTPUT", str(notebook_report.parent))
        nb = nbformat.read(ROOT / "notebooks" / f"{stage}.ipynb", as_version=4)
        client = NotebookClient(nb, timeout=120, kernel_name="bitcoin-test", resources={
            "metadata": {"path": str(ROOT / "notebooks")}
        })
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(client.async_execute())
        with python_report.open(encoding="utf-8", newline="") as first:
            left_header, *left = csv.reader(first)
        with notebook_report.open(encoding="utf-8", newline="") as second:
            right_header, *right = csv.reader(second)
        result["column_match"] = left_header == right_header == ["check", "value"]
        result["row_count_match"] = len(left) == len(right) and bool(left)
        result["numeric_values_match"] = result["row_count_match"] and all(
            len(a) == len(b) == 2 and a[0] == b[0] and values_match(a[1], b[1])
            for a, b in zip(left, right)
        )
        assert all(result[field] is True for field in fields[3:6]), result
        for mode, source in (("python", python_report), ("notebook", notebook_report)):
            evidence = report.parent / "setup_validation" / mode / source.name
            evidence.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, evidence)
            result[f"{mode}_output"] = evidence.relative_to(ROOT).as_posix()
        result["validation_status"] = "passed"
    except Exception as error:
        result["error_message"] = str(error)
        raise
    finally:
        report.parent.mkdir(parents=True, exist_ok=True)
        with report.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerow(result)
