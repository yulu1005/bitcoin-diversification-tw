"""以目前測試用 Python 建立暫時 Notebook 核心，避免選到其他環境。"""

import json
import sys

import pytest


@pytest.fixture(autouse=True, scope="session")
def local_kernel(tmp_path_factory):
    from pytest import MonkeyPatch

    data = tmp_path_factory.mktemp("jupyter")
    kernel = data / "kernels/bitcoin-test"
    kernel.mkdir(parents=True)
    (kernel / "kernel.json").write_text(json.dumps({
        "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
        "display_name": "Bitcoin test", "language": "python",
    }), encoding="utf-8")
    with MonkeyPatch.context() as patch:
        patch.setenv("JUPYTER_PATH", str(data))
        patch.setenv("JUPYTER_RUNTIME_DIR", str(data / "runtime"))
        yield
