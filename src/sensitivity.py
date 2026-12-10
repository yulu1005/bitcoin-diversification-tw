"""使用共同回測引擎逐一比較研究情境。"""

from copy import deepcopy

import numpy as np
import pandas as pd

from src.asset_analysis import ASSETS
from src.diversification import calculate
from src.metrics import evaluate
from src.portfolio import simulate


def run_experiments(prices, weekly_prices, asset_returns, rates, formal_weekly, formal_daily,
                    local_coverage, settings):
    config = settings["portfolio"]
    fees = config["costs"]
    annualization = settings["research"]["weeks_per_year"]

    def performance(tables, params):
        return evaluate(
            tables["portfolio_weekly_returns"], rates,
            {name: tables[f"strategy_{name}_daily"] for name in params["portfolio"]["weights"]},
            params,
        )["performance_summary"]

    baseline = evaluate(formal_weekly, rates, formal_daily, settings)["performance_summary"]
    # E3 採 V5 正式配置網格。A 保留為每次比較的共同基準。
    grid_settings = deepcopy(settings)
    weights = grid_settings["portfolio"]["weights"]
    weights.clear()
    weights["A"] = {"stock": 1, "btc": 0}
    for btc in config["sensitivity_btc_weights"]:
        if btc > 0:
            weights[f"btc_{btc:.3f}"] = {"stock": 1 - btc, "btc": btc}
    weight_results = performance(simulate(prices, weekly_prices, grid_settings, fees), grid_settings)

    # E4 取既有策略部位，切段期初以該段首週之前最後一個共同估值日為基準。
    def segment(mask, name):
        subset = formal_weekly.loc[mask].copy()
        if len(subset) < 2:
            raise ValueError(f"{name} 的每週報酬不足")
        positions = np.flatnonzero(mask)
        if not np.array_equal(positions, np.arange(positions[0], positions[-1] + 1)):
            raise ValueError(f"{name} 的週資料不連續")
        prior_date = (formal_weekly.valuation_date.iloc[positions[0] - 1]
                      if positions[0] else prices.date.iloc[0])
        end = subset.valuation_date.iloc[-1]
        segments = {}
        for key, frame in formal_daily.items():
            window = frame.loc[frame.date.between(prior_date, end)].copy()
            if positions[0]:
                base = window.portfolio_value.iloc[0]
                window["portfolio_value"] *= config["initial_twd"] / base
                window.loc[window.index[0], "transaction_cost"] = 0
                window["is_entry"] = False
            segments[key] = window.reset_index(drop=True)
        output = evaluate(subset, rates.loc[rates.week_id.isin(subset.week_id)], segments, settings)[
            "performance_summary"].rename(columns={"ending_nav": "normalized_ending_nav"})
        output["period"] = name
        output["start_valuation"] = prior_date
        output["end_valuation"] = end
        return output

    matched = formal_weekly[["week_id"]].merge(asset_returns[["week_id", "market_period"]],
                                               on="week_id", validate="one_to_one")
    subperiods = pd.concat([segment(matched.market_period.eq(period), period)
                           for period in config["subperiods"]], ignore_index=True)
    condition = calculate(asset_returns, settings)["subperiod_diversification"][
        ["period", "pearson", "correlation_threshold", "infinitesimal_reduces"]]
    subperiods = subperiods.merge(condition, on="period", validate="many_to_one")
    cutoff = pd.Timestamp(settings["research"]["paper_cutoff"])
    pre = formal_weekly.valuation_date.le(cutoff)
    paper = pd.concat([segment(pre, "through_paper_cutoff"),
                       segment(~pre, "extended_sample")], ignore_index=True)

    # E5 各次只切換一項條件。買入持有包含初始建倉交易成本。
    hold = performance(simulate(prices, weekly_prices, settings, fees, rebalance=False), settings)
    no_cost = performance(simulate(prices, weekly_prices, settings, dict.fromkeys(fees, 0.0)), settings)
    rebalancing = pd.concat([baseline.assign(scenario="monthly"), hold.assign(scenario="buy_and_hold")],
                           ignore_index=True)
    costs = pd.concat([baseline.assign(scenario="with_cost"), no_cost.assign(scenario="without_cost")],
                     ignore_index=True)

    # E6 的 MAX 資料缺乏完整、已核實的同時點成交。保留缺口，避免補入市場價格。
    study_sessions = prices.date.dt.strftime("%Y-%m-%d")
    local = local_coverage.loc[local_coverage.source.eq("btc_twd")].set_index("date")
    status = local.status.reindex(study_sessions).fillna("missing").value_counts()
    e6 = pd.DataFrame([dict(comparison="Kraken USD x CBC FX vs MAX BTC/TWD",
                            status="pending_matching_valuations", valuation_dates=len(study_sessions),
                            cutoff_minute_positive_volume=int(status.get("cutoff_bucket", 0)),
                            earlier_bucket_only=int(status.get("earlier_bucket_candidate", 0)),
                            no_verified_positive_volume=int(len(study_sessions) -
                                status.get("cutoff_bucket", 0) - status.get("earlier_bucket_candidate", 0)))])

    # 理論曲線用每週算術期望與共變異數；歷史回測績效保存在獨立表格。
    fields = list(ASSETS.values())
    means = asset_returns[fields].mean().to_numpy() * annualization
    curve = calculate(asset_returns, settings)["theoretical_weight_curve"]
    curve = curve.loc[curve.period.eq("full_sample")].copy()
    curve["annualized_arithmetic_return"] = (1 - curve.btc_weight) * means[0] + curve.btc_weight * means[1]
    return {"weight_sensitivity": weight_results, "subperiod_performance": subperiods,
            "paper_cutoff_comparison": paper, "rebalancing_comparison": rebalancing,
            "cost_sensitivity": costs, "data_source_comparison": e6, "mean_variance_curve": curve}
