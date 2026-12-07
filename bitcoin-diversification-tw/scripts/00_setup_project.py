# %% [markdown]
# # 00 專案初始化
#
# 檢查 Python 環境與兩份 YAML，驗證 V5 的配置設定能由兩個入口讀取。
# 輸入為專案設定檔。輸出為初始化摘要 CSV 與執行日誌。
# 本階段驗收範圍為環境與設定，資料覆蓋及待確認方法須另行核實。

# %%
import csv
import hashlib
import logging
import os
import sys
from importlib.metadata import version
from pathlib import Path

start = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
root = next(
    (path for path in (start, *start.parents) if (path / "config/settings.yaml").is_file()),
    None,
)
if root is None:
    raise FileNotFoundError("請在專案或 notebooks 目錄中啟動")
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from src.config_loader import load_configuration

DATA_DIRECTORIES = (
    "raw/stock", "raw/crypto", "raw/forex", "raw/risk_free",
    "interim", "processed", "metadata",
)
RESULT_DIRECTORIES = (
    "data_quality", "asset_analysis", "diversification", "backtest",
    "performance", "statistics", "robustness", "tables", "figures",
)

# %% [markdown]
# ## 驗證設定與執行環境
#
# 將研究參數與來源設定的 SHA-256 指紋寫入摘要，保留版本追溯能力。

# %%
def main() -> None:
    """建立初始化摘要與案內日誌。"""
    if sys.version_info < (3, 11):
        raise RuntimeError("此專案需要 Python 3.11 或更新版本")
    settings, sources = load_configuration(root)
    for directory in DATA_DIRECTORIES:
        (root / "data" / directory).mkdir(parents=True, exist_ok=True)
    for directory in RESULT_DIRECTORIES:
        (root / "results" / directory).mkdir(parents=True, exist_ok=True)
    (root / "literature/papers").mkdir(parents=True, exist_ok=True)
    output = Path(os.environ.get("BITCOIN_SETUP_OUTPUT", root / "results/data_quality"))
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / "00_setup_project.log" if os.environ.get("BITCOIN_SETUP_OUTPUT") else root / "logs/00_setup_project.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    requirements = (root / "requirements.txt").read_text(encoding="utf-8").splitlines()
    rows = [
        ("python", sys.version.split()[0]),
        ("portfolio_validation", "passed"),
        ("strategy_count", len(settings["portfolio"]["weights"])),
        ("source_count", len(sources)),
        ("pending_count", len(settings["pending"])),
    ]
    for name in ("settings.yaml", "data_sources.yaml"):
        digest = hashlib.sha256((root / "config" / name).read_bytes()).hexdigest()
        rows.append((name, digest))
    for package in requirements:
        rows.append((f"package:{package}", version(package)))

    with (output / "setup_report.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("check", "value"))
        writer.writerows(rows)

    logger = logging.getLogger("bitcoin.setup")
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(log_path, encoding="utf-8")
    logger.addHandler(handler)
    try:
        logger.info("初始化通過。待確認事項：%s", ", ".join(settings["pending"]))
    finally:
        logger.removeHandler(handler)
        handler.close()
    print(f"初始化通過，摘要：{output / 'setup_report.csv'}")


if __name__ == "__main__":
    main()
