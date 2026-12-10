"""驗證初始化讀取與無效配置拒絕規則。"""

from pathlib import Path
import shutil

import pytest

from src.config_loader import load_configuration, project_root

ROOT = Path(__file__).resolve().parents[1]


def test_load_configuration():
    assert project_root(ROOT / "notebooks") == ROOT
    settings, sources = load_configuration(ROOT)
    assert settings["portfolio"]["weights"]["C"]["btc"] == 0.055
    assert sources["btc_usd"]["symbol"] == "BTC-USD"


def test_rejects_invalid_weights(tmp_path):
    shutil.copytree(ROOT / "config", tmp_path / "config")
    path = tmp_path / "config/settings.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("0.969", "0.99"), encoding="utf-8")
    with pytest.raises(ValueError, match="B"):
        load_configuration(tmp_path)
