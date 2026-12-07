"""讀取研究設定並檢查初始化所需的結構與權重。"""

from datetime import date
from math import isclose, isfinite
from pathlib import Path

import yaml


def project_root(start: Path) -> Path:
    """從腳本或 Notebook 工作目錄向上尋找專案根目錄。"""
    start = start.resolve()
    for directory in (start, *start.parents):
        if (directory / "config/settings.yaml").is_file() and (directory / "pyproject.toml").is_file():
            return directory
    raise FileNotFoundError(f"找不到專案根目錄：{start}")


def read_mapping(path: Path) -> dict:
    """讀取 UTF-8 YAML，要求最外層為映射。"""
    with path.open(encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} 最外層必須是 YAML 映射")
    return data


def load_configuration(root: Path) -> tuple[dict, dict]:
    """載入研究與資料來源設定，驗證日期、配置和必要資料類別。"""
    settings = read_mapping(root / "config/settings.yaml")
    sources = read_mapping(root / "config/data_sources.yaml")["sources"]
    research = settings["research"]
    portfolio = settings["portfolio"]
    if not date.fromisoformat(research["raw_start_candidate"]) <= date.fromisoformat(research["start"]) <= date.fromisoformat(research["end"]):
        raise ValueError("資料起始日、研究起始日及研究截止日順序錯誤")
    if set(portfolio["weights"]) != set("ABCD"):
        raise ValueError("須設定 A、B、C、D 四組策略")
    for strategy, weights in portfolio["weights"].items():
        if not isinstance(weights, dict) or set(weights) != {"stock", "btc"}:
            raise ValueError(f"{strategy} 須包含 stock 與 btc 權重")
        if any(type(value) not in (int, float) or not isfinite(value) or not 0 <= value <= 1 for value in weights.values()):
            raise ValueError(f"{strategy} 權重須為 0 至 1 的有限實數")
        if not isclose(sum(weights.values()), 1.0, abs_tol=1e-12, rel_tol=0):
            raise ValueError(f"{strategy} 權重總和須等於 1")
    if set(sources) != {"stock", "btc_usd", "forex", "risk_free", "btc_twd"}:
        raise ValueError("資料來源須包含完整的五種資料")
    if any(not isinstance(source, dict) or not source.get("url") for source in sources.values()):
        raise ValueError("每個資料來源須提供網址")
    return settings, sources
