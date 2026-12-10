# %% [markdown]
# # 03 日／週共同估值資料
#
# 02 品質閘門通過且輸入雜湊相符後才執行。預覽使用獨立候選資料與目錄。
# 正式模式須先確認固定或機動定存與不完整週規則。預覽並列兩種利率，保留不完整週標記。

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
from src.preprocessing import prepare_market_data, require_validated_inputs

# %%
settings, _ = load_configuration(root)
preview = os.environ.get("BITCOIN_PREPROCESS_PREVIEW") == "1"
candidate = root / "results/data_quality/0050_reconstruction"
raw = candidate / "raw" if preview else root / "data/raw"
quality = (candidate / "02" if preview else root / "results/data_quality") / "validation_summary.json"
formal_output = root / "data/processed"
default_output = candidate / "03" if preview else formal_output
output = Path(os.environ.get("BITCOIN_PREPROCESS_OUTPUT", default_output)).resolve()
if preview and output.is_relative_to(formal_output.resolve()):
    raise ValueError("候選預覽須使用獨立目錄")

require_validated_inputs(raw, quality)
method = settings.get("preprocessing", {})
if not preview:
    rate_variant = method.get("risk_free_variant")
    include_partial = method.get("include_partial_weeks")
    if (rate_variant not in {"fixed", "floating"} or not isinstance(include_partial, bool)
            or method.get("risk_free_timing") != "last_effective_before_week_start"):
        raise ValueError("03 正式模式須確認定存類型、利率生效時點與不完整週規則")
else:
    rate_variant, include_partial = None, True

# %% [markdown]
# ## 對齊價格及計算報酬
#
# BTC/USD 乘以前一已公布日匯率換算新台幣。週頻使用台北日曆週最後交易日收盤，
# 無交易週沿用上次共同估值並標記。保留 2019 年末共同估值作首期報酬基準。

# %%
tables = prepare_market_data(raw, settings, rate_variant=rate_variant, include_partial_weeks=include_partial)
output.mkdir(parents=True, exist_ok=True)
for name, table in tables.items():
    table.to_csv(output / f"{name}.csv", index=False, encoding="utf-8")
summary = {"mode": "preview" if preview else "formal",
           "input_quality_summary": quality.relative_to(root).as_posix(),
           "rows": {name: len(frame) for name, frame in tables.items()},
           "carried_weeks": int(tables["aligned_weekly_prices"].is_carried_forward.sum()),
           "partial_weeks": int(tables["aligned_weekly_prices"].is_partial.sum()),
           "risk_free_variant": rate_variant}
(output / "preprocessing_summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
