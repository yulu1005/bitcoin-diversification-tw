# %% [markdown]
# # 10 研究成果整合
#
# 整合 E1–E6、RQ1–RQ3 與 H1–H3。正式輸入分別保留雜湊。
# 報酬、波動與最大回撤用百分比顯示。相對基準的波動差以百分點表示。
# 圖表與正式表格由相同數值繪製，依 V10 補充輸出更新實驗狀態。

# %%
import hashlib
import json
import os
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import pandas as pd

origin = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
root = next(path for path in (origin, *origin.parents) if (path / "config/settings.yaml").is_file())
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from src.config_loader import load_configuration

settings, _ = load_configuration(root)
source = root / "results"
output = Path(os.environ.get("BITCOIN_RESULTS_OUTPUT", source))
tables = output / "tables"
figures = output / "figures"
tables.mkdir(parents=True, exist_ok=True)
figures.mkdir(parents=True, exist_ok=True)
used = {}

def read(path):
    filename = source / path
    used[path] = hashlib.sha256(filename.read_bytes()).hexdigest()
    return pd.read_csv(filename)


performance = read("performance/performance_summary.csv")
risk = read("performance/risk_comparison.csv")
assets = read("asset_analysis/asset_summary.csv")
stress = read("asset_analysis/stress_period_analysis.csv").set_index("metric")
theory = read("diversification/diversification_condition.csv").iloc[0]
h1 = read("statistics/h1_test.csv").query("primary and metric == 'threshold_minus_pearson'").iloc[0]
inference = read("statistics/confidence_intervals.csv")
if not inference.verdict_status.eq("formal").all():
    raise ValueError("成果整合須使用正式檢定")
subperiod = read("robustness/subperiod_performance.csv")
cutoff = read("robustness/paper_cutoff_comparison.csv")
grid = read("robustness/weight_sensitivity.csv")
rebalance = read("robustness/rebalancing_comparison.csv")
costs = read("robustness/cost_sensitivity.csv")
e6 = read("robustness/data_source_comparison.csv").iloc[0]
supplement = "v10_supplement"
manifest = source / supplement / "input_sha256.json"
supplement_completed = manifest.is_file()
e6_status = e6.status
e6_scope = "本地市場估值分鐘覆蓋"
e6_evidence = "robustness/data_source_comparison.csv"
power_scope = "模擬設計待確認"
power_evidence = "statistics/power_analysis.csv"
power_status = read(power_evidence).iloc[0].status
e6_note = (f"E6 覆蓋 {int(e6.valuation_dates)} 日，其中 {int(e6.cutoff_minute_positive_volume)} 日在估值分鐘有正成交量。"
           "配對價格溢價待補。")
power_note = "獨立檢定力模擬仍待執行。"
settings_note = "08c 設定選擇穩健性待執行。"
if supplement_completed:
    used[f"{supplement}/input_sha256.json"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
    for filename, digest in json.loads(manifest.read_text(encoding="utf-8")).items():
        if hashlib.sha256((root / filename).read_bytes()).hexdigest() != digest:
            raise ValueError(f"V10 補充分析輸入已變更，請重跑補充分析：{filename}")
    e6_evidence = f"{supplement}/local_premium_summary.csv"
    premium = read(e6_evidence).iloc[0]
    e6_status = premium.status
    e6_scope = "MAX 估值前一分鐘收盤價與 Kraken 換算價溢價"
    e6_note = (f"E6 在 {int(premium.valuation_dates)} 日中配對 {int(premium.paired_dates)} 日"
               f"（{premium.paired_fraction:.1%}），MAX 價格溢價中位數為 {premium['median']:.3%}，"
               f"第 5 至 95 百分位為 {premium.p05:.3%} 至 {premium.p95:.3%}。")
    power_evidence = f"{supplement}/power_analysis.csv"
    power = read(power_evidence)
    observed = power.query("model == 'empirical_stationary' and scenario == 'observed_effect'")
    observed = observed.loc[observed.weeks.eq(observed.weeks.min())].set_index("strategy")
    power_status = observed.status.iloc[0]
    power_scope = "H2 週固定權重檢定力模擬"
    power_note = (f"在正式樣本長度與估計的波動降幅下，H2 模擬檢定力為 "
                  f"B {observed.loc['B', 'power']:.1%}、C {observed.loc['C', 'power']:.1%}。"
                  "模擬採週固定權重、零成本及 499 次內層重抽樣。")
    grid_power = power.query("model == 'empirical_stationary' and scenario == 'effect_grid'")
    length_power = power.query("model == 'empirical_stationary' and scenario == 'observed_effect'")
    targets = []
    for strategy in observed.index:
        points = grid_power.loc[grid_power.strategy.eq(strategy)].sort_values("target_decline_pp")
        crossings = points.power.ge(.8).to_numpy().nonzero()[0]
        decline_text = "本次權重效果網格未達 80%"
        if len(crossings):
            index = crossings[0]
            upper = points.iloc[index]
            threshold = upper.target_decline_pp
            if index:
                lower = points.iloc[index - 1]
                threshold = lower.target_decline_pp + (
                    (0.8 - lower.power) / (upper.power - lower.power)
                    * (upper.target_decline_pp - lower.target_decline_pp)
                )
            decline_text = f"80% 檢定力的波動降幅約 {threshold:.2f} 個百分點（網格內插）"
        lengths = length_power.loc[length_power.strategy.eq(strategy) & length_power.power.ge(.8), "weeks"]
        length_text = (f"達 80% 的最短測試長度為 {int(lengths.min()):,} 週" if len(lengths)
                       else "測試長度內未達 80%")
        targets.append(f"{strategy} 組{decline_text}，維持樣本估計效果時{length_text}")
    power_note += " " + "。".join(targets) + "。"
    h1_settings = read(f"{supplement}/settings_h1.csv").query("metric == 'threshold_minus_pearson'")
    inference_settings = read(f"{supplement}/settings_inference.csv")
    supported = h1_settings.ci_low.gt(0).sum()
    significant = inference_settings.holm_p.lt(settings["statistics"]["alpha"]).sum()
    settings_note = (f"08c 共 {len(h1_settings)} 種情境（含主設定），其中 {supported} 種支持 H1。"
                     f"H2、H3 共 {significant} 項達顯著水準，"
                     f"Holm p 介於 {inference_settings.holm_p.min():.3f} 至 {inference_settings.holm_p.max():.3f}。")
drawdown = read("performance/drawdown_series.csv")
rolling = read("asset_analysis/rolling_correlation.csv")
final = performance.merge(risk, on=["strategy", "btc_weight"], validate="one_to_one")
final.to_csv(tables / "final_performance_summary.csv", index=False, encoding="utf-8")

# %% [markdown]
# ## 研究假設、實驗、文獻與研究問題對照

# %%
hypotheses = pd.concat([
    pd.DataFrame([dict(hypothesis="H1", strategy="asset_pair",
                       estimand="相關門檻減實際相關", estimate=h1.estimate,
                       ci_low=h1.ci_low, ci_high=h1.ci_high,
                       conclusion="支持分散條件" if h1.ci_low > 0 else "證據不足")]),
    inference.assign(estimand=inference.hypothesis.map({"H2": "對數變異數比", "H3": "年化 Sharpe 差"}),
                     conclusion=inference.hypothesis_supported.map({True: "支持預期方向", False: "證據不足"}))[
        ["hypothesis", "strategy", "estimand", "estimate", "ci_low", "ci_high", "holm_p", "conclusion"]
    ],
], ignore_index=True)

experiments = pd.DataFrame([
    ("E1", "正式完成", "資產特性、理論與 H1", "asset_analysis/asset_summary.csv;diversification/diversification_condition.csv;statistics/h1_test.csv"),
    ("E2", "正式完成", "回測績效、H2 與 H3", "performance/performance_summary.csv;statistics/confidence_intervals.csv"),
    ("E3", "正式完成", "配置權重敏感度", "robustness/weight_sensitivity.csv"),
    ("E4", "正式完成", "市場子期間與論文截止日前後", "robustness/subperiod_performance.csv;robustness/paper_cutoff_comparison.csv"),
    ("E5", "正式完成", "再平衡與交易成本對照", "robustness/rebalancing_comparison.csv;robustness/cost_sensitivity.csv"),
    ("E6", e6_status, e6_scope, e6_evidence),
    ("檢定力", power_status, power_scope, power_evidence),
    ("08c", "正式完成" if supplement_completed else "待執行", "HAC、利率與不完整週敏感度",
     f"{supplement}/settings_inference.csv" if supplement_completed else ""),
], columns=["experiment", "status", "scope", "evidence"])

h1_finding = "H1 門檻差的 95% 區間為正" if h1.ci_low > 0 else "H1 門檻差區間未能支持分散條件"
support_count = int(inference.hypothesis_supported.sum())
p_summary = f"H2 與 H3 共 {support_count}／{len(inference)} 項比較支持預期方向（Holm 校正後 5% 水準）"
bc = final.loc[final.strategy.isin(["B", "C"])]
lower_vol = "、".join(bc.loc[bc.annualized_volatility_minus_A.lt(0), "strategy"]) or "無"
deeper_dd = "、".join(bc.loc[bc.max_drawdown_at_common_valuation_minus_A.lt(0), "strategy"]) or "無"
description = f"在 B、C 兩個主比較中，波動低於 A 的組別為 {lower_vol}；共同估值回撤深於 A 的組別為 {deeper_dd}"
p1 = subperiod.query("period == 'P1'").iloc[0]
p1_relation = "高於" if p1.pearson > p1.correlation_threshold else "等於或低於"
questions = pd.DataFrame([
    ("RQ1", "0050 與 BTC 的分散條件", "E1", f"{h1_finding}；P1 相關{p1_relation}門檻"),
    ("RQ2", "低權重配置的回測績效", "E2", f"{description}；{p_summary}"),
    ("RQ3", "結果對設定與期間是否敏感", "E3–E6", "分期與再平衡方式會改變觀察結果。E6 提供本地價格覆蓋與配對溢價。"),
], columns=["question", "scope", "experiment", "finding"])

literature = pd.DataFrame([
    ("Borri et al. (2026), V4", "整體加密貨幣配置與不同投資人約束",
     "借用 3.1%、5.5% 為固定情境並依資料截止日切分；本研究標的是 BTC 與 0050",
     "https://arxiv.org/abs/2510.14435v4"),
    ("Markowitz (1952)", "均值與變異數的資產配置",
     "採樣本共變異數解釋局部分散條件及最低變異數權重",
     "https://doi.org/10.1111/j.1540-6261.1952.tb01525.x"),
    ("Ledoit & Wolf (2008)", "Sharpe 差的 studentized 時間序列 Bootstrap",
     "保留差異與重新估計標準誤架構，使用本研究確認的配對抽樣及 Bartlett HAC",
     "https://www.ledoit.net/jef2008_abstract.htm"),
    ("Ledoit & Wolf (2011)", "對數變異數比的 studentized 時間序列 Bootstrap",
     "使用對數變異數比並在假設內做 Holm 校正",
     "https://ledoit.net/wilmott_abstract.htm"),
], columns=["study", "scope", "comparison", "source_url"])
for name, frame in (("hypothesis_summary", hypotheses), ("experiment_summary", experiments),
                    ("research_question_summary", questions), ("literature_comparison", literature)):
    frame.to_csv(tables / f"{name}.csv", index=False, encoding="utf-8")

# %% [markdown]
# ## 統一圖表的尺度與標籤

# %%
colors = {"A": "#6C7A89", "B": "#218380", "C": "#2364AA", "D": "#D17A22"}

def save(figure, name):
    figure.tight_layout()
    figure.savefig(figures / f"10_{name}.png", dpi=150)
    plt.close(figure)


figure, axis = plt.subplots(figsize=(7, 4))
for row in final.itertuples():
    axis.scatter(row.annualized_volatility, row.annualized_return,
                 color=colors[row.strategy], label=f"{row.strategy} ({row.btc_weight:.1%})")
axis.set(xlabel="Annualized volatility", ylabel="Annualized return", title="Historical portfolio results")
axis.xaxis.set_major_formatter(PercentFormatter(1))
axis.yaxis.set_major_formatter(PercentFormatter(1))
axis.legend()
save(figure, "risk_return")

drawdown["date"] = pd.to_datetime(drawdown.date)
axis = drawdown.pivot(index="date", columns="strategy", values="drawdown").plot(
    figsize=(8, 4), color=colors, title="Drawdown at common TWSE valuation times")
axis.yaxis.set_major_formatter(PercentFormatter(1))
save(axis.figure, "drawdown")

rolling["valuation_date"] = pd.to_datetime(rolling.valuation_date)
axis = rolling.set_index("valuation_date").pearson.plot(figsize=(8, 4), color=colors["C"],
                                                         title="52-week rolling Pearson correlation")
axis.axhline(0, color="gray", linewidth=0.8)
axis.set_ylim(-1, 1)
save(axis.figure, "rolling_correlation")

axis = grid.plot(x="btc_weight", y="annualized_volatility", color=colors["C"], marker="o",
                 legend=False, title="BTC weight sensitivity in the historical backtest")
axis.set(xlabel="BTC weight", ylabel="Annualized volatility")
axis.xaxis.set_major_formatter(PercentFormatter(1))
axis.yaxis.set_major_formatter(PercentFormatter(1))
save(axis.figure, "weight_sensitivity")

# %% [markdown]
# ## 可供期末報告使用的整合稿

# %%
def markdown(header, rows):
    def line(items):
        return "| " + " | ".join(str(value) for value in items) + " |"
    return "\n".join([line(header), line(["---"] * len(header)), *(line(row) for row in rows)])


performance_table = markdown(
    ["策略", "BTC", "累積報酬", "年化報酬", "年化波動", "最大回撤", "Sharpe", "波動差 vs A", "Sharpe 差 vs A", "成本（元）"],
    [(r.strategy, f"{r.btc_weight:.1%}", f"{r.cumulative_return:.2%}", f"{r.annualized_return:.2%}",
      f"{r.annualized_volatility:.2%}", f"{r.max_drawdown_at_common_valuation:.2%}", f"{r.sharpe_ratio:.3f}",
      f"{100*r.annualized_volatility_minus_A:+.2f} 百分點", f"{r.sharpe_ratio_minus_A:+.3f}",
      f"{r.cumulative_cost_twd:,.0f}") for r in final.itertuples()],
)
hypothesis_table = markdown(["假設", "比較", "估計量", "估計", "95% CI", "Holm p", "結論"],
    [(r.hypothesis, r.strategy, r.estimand, f"{r.estimate:.4f}", f"[{r.ci_low:.4f}, {r.ci_high:.4f}]",
      f"{r.holm_p:.3f}" if pd.notna(r.holm_p) else "—", r.conclusion) for r in hypotheses.itertuples()])
lowest = grid.loc[grid.annualized_volatility.idxmin()]
btc_assets = assets.loc[assets.asset.eq("BTC")].iloc[0]
stock_assets = assets.loc[assets.asset.eq("0050")].iloc[0]
stress_mean = stress.loc["btc_mean_weekly_return"]
monthly_c = rebalance.query("strategy == 'C' and scenario == 'monthly'").iloc[0]
hold_c = rebalance.query("strategy == 'C' and scenario == 'buy_and_hold'").iloc[0]
net_c = costs.query("strategy == 'C' and scenario == 'with_cost'").iloc[0]
free_c = costs.query("strategy == 'C' and scenario == 'without_cost'").iloc[0]
start = settings["research"]["start"]
end = settings["research"]["end"]
weeks = int(final.weeks.iloc[0])

report = f"""# 0050 與比特幣的風險分散研究

## 摘要

本研究以 {start} 至 {end} 的 {weeks} 個配對週觀察，使用新台幣計價，比較純 0050 與三種 BTC 權重。{h1_finding}。{p_summary}。{description}。

## 研究設計

以證交所收盤及公司行動重建 0050 含息指數。BTC 採台北 13:30 前 5 分鐘內最後成交，使用估值前已公布的央行匯率。組合於 2019 年末建倉，首次成本進入首週，每月底訊號於次一台股共同估值日執行。主無風險利率為臺銀一年期固定定存的等效週利率。

## 資產特性與分散條件

0050 與 BTC 年化波動分別為 {stock_assets.annualized_volatility:.2%} 與 {btc_assets.annualized_volatility:.2%}。全期 Pearson 係數為 {theory.pearson:.3f}，門檻為 {theory.correlation_threshold:.3f}。樣本內長倉最低變異數 BTC 權重為 {theory.long_only_min_weight:.2%}。在 0050 表現最差的 {int(stress_mean.stress_weeks)} 週，BTC 平均週報酬為 {stress_mean.estimate:.2%}，描述性區間為 [{stress_mean.ci_low:.2%}, {stress_mean.ci_high:.2%}]。壓力期採最差固定筆數，切點未出現同值。

![52 週滾動相關](figures/10_rolling_correlation.png)

## 扣成本績效

{performance_table}

最大回撤以台股共同估值時點衡量。Sharpe 使用週超額報酬，年化報酬採實際經過年數。

![共同估值回撤](figures/10_drawdown.png)

![歷史風險與報酬](figures/10_risk_return.png)

## 假設檢定

{hypothesis_table}

H2 與 H3 採 8 週配對 Stationary Bootstrap、10,000 次重抽樣與固定 8 週截尾 Bartlett HAC。表中區間為各別 95% 區間，顯著性判斷採各假設內的 Holm 校正。

## 穩健性與限制

- 權重網格最低波動出現在 BTC {lowest.btc_weight:.1%}，約 {lowest.annualized_volatility:.2%}。P1 的 5.5% 組波動高於 A，P2、P3 較低。原文截止日前後比較是同一歷史樣本的延伸。
- 5.5% 組的月度再平衡及買進持有波動分別為 {monthly_c.annualized_volatility:.2%} 與 {hold_c.annualized_volatility:.2%}。月度策略含成本和零成本的年化報酬分別為 {net_c.annualized_return:.2%} 與 {free_c.annualized_return:.2%}。
- {e6_note}
- {power_note}
- {settings_note}
- 正式回測含 5 個沿用估值的無交易週及首尾 2 個不完整週。樣本內最低變異數權重用於解釋理論分散條件。

![配置權重敏感度](figures/10_weight_sensitivity.png)

## 文獻定位

{markdown(["文獻", "本研究對照"], [(f"[{r.study}]({r.source_url})", r.comparison) for r in literature.itertuples()])}

完整實驗與資料來源路徑見 [實驗總表](tables/experiment_summary.csv)，研究問題見 [對照表](tables/research_question_summary.csv)。
"""
(output / "research_results.md").write_text(report, encoding="utf-8")
(output / "research_results_sha256.json").write_text(
    json.dumps(used, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(final.to_string(index=False))
print(hypotheses.to_string(index=False))
