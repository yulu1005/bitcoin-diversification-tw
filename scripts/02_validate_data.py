# %% [markdown]
# # 02 資料品質檢查
#
# 對應 V5 §5.3。以同一份 01 原始資料檢查缺值、重複、股息與分割、共同估值時點及資料可用性。
# 輸出保留缺口、分割檢核及極端報酬標記。重大問題存在時，摘要標記 03 尚未就緒。

# %%
import json
import os
import sys
from pathlib import Path

start_path = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
root = next(path for path in (start_path, *start_path.parents) if (path / "config/settings.yaml").is_file())
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from src.config_loader import load_configuration
from src.data_validator import audit_data

# %% [markdown]
# ## 驗證正式資料快照
#
# 使用者可選擇獨立輸出目錄。FX 表只展示估值時可取得的前一央行報價日期。
# 利率尚未轉為週頻，股息和股票分割檢核只供驗收；本階段不產生回測用序列。

# %%
settings, sources = load_configuration(root)
raw = Path(os.environ.get("BITCOIN_VALIDATION_RAW", root / "data/raw"))
output = Path(os.environ.get("BITCOIN_VALIDATION_OUTPUT", root / "results/data_quality"))
manifest = Path(os.environ.get("BITCOIN_VALIDATION_MANIFEST", root / "data/metadata/download_manifest.csv"))
frames, summary = audit_data(raw, settings, sources, manifest, root)

# %%
output.mkdir(parents=True, exist_ok=True)
for name, frame in frames.items():
    frame.to_csv(output / f"{name}.csv", index=False, encoding="utf-8")
(output / "validation_summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(frames["data_quality_report"].to_string(index=False))
print(f"02 驗收狀態：{summary['status']}。輸出：{output}")
