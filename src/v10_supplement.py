"""V10 補充分析沿用正式輸入與主檢定統計量。"""

from copy import deepcopy

import numpy as np
import pandas as pd

from src.bootstrap import paired_indices
from src.statistical_tests import analyze, effect_influence, hac_se


def settings_sensitivity(paired, strategies, settings):
    scenarios = {"primary": {}, **settings["v10_supplement"]["settings_scenarios"]}
    h1_rows, test_rows = [], []
    for name, change in scenarios.items():
        params = deepcopy(settings)
        stats = params["statistics"]
        stats.update(sensitivity_block_weeks=[], circular_block_sensitivity=False)
        stats["hac_lags"] = change.get("hac_lags", stats["hac_lags"])
        sample = paired.loc[~paired.is_partial] if change.get("exclude_partial") else paired
        rate_column = change.get("rate_column", "risk_free_return")
        assets = sample[["stock_return", "btc_return"]].to_numpy()
        returns = sample[[f"{strategy}_return" for strategy in ["A", *strategies]]].to_numpy()
        excess = returns - sample[rate_column].to_numpy()[:, None]
        tables, _ = analyze(assets, returns, excess, strategies, params)
        metadata = dict(scenario=name, weeks=len(sample), rate_column=rate_column)
        h1_rows.append(tables["h1_test"].assign(**metadata))
        test_rows.append(tables["confidence_intervals"].assign(**metadata))
    return pd.concat(h1_rows, ignore_index=True), pd.concat(test_rows, ignore_index=True)


def local_premium(daily, candles, coverage):
    # MAX 蠟燭為左閉右開，使用結束於估值時點且有正成交量的分鐘收盤。
    eligible = candles.loc[
        candles.volume.gt(0)
        & candles.bucket_end_utc.eq(candles.valuation_utc)
        & (pd.to_datetime(candles.bucket_end_utc) - pd.to_datetime(candles.bucket_start_utc))
        .eq(pd.Timedelta(minutes=1)),
        ["date", "valuation_utc", "bucket_start_utc", "bucket_end_utc", "close", "volume"],
    ].rename(columns={"close": "max_close_twd", "volume": "max_volume"})
    matched = daily[["date", "valuation_utc", "btc_twd", "seconds_before_cutoff", "fx_quote_date"]].merge(
        eligible, on=["date", "valuation_utc"], validate="one_to_one",
    ).rename(columns={"btc_twd": "kraken_converted_twd"})
    expected = coverage.loc[
        coverage.source.eq("btc_twd") & coverage.status.eq("cutoff_bucket"), "date"
    ]
    if set(matched.date) != set(expected).intersection(daily.date):
        raise ValueError("MAX 配對日期與正式覆蓋清冊不一致")
    if matched.empty or not matched[["max_close_twd", "kraken_converted_twd"]].gt(0).all().all():
        raise ValueError("MAX 配對價格須為正值")
    matched["premium"] = matched.max_close_twd / matched.kraken_converted_twd - 1
    value = matched.premium
    summary = pd.DataFrame([dict(
        status="completed_descriptive", valuation_dates=len(daily), paired_dates=len(matched),
        paired_fraction=len(matched) / len(daily), mean=value.mean(), median=value.median(),
        p05=value.quantile(.05), p25=value.quantile(.25), p75=value.quantile(.75), p95=value.quantile(.95),
    )])
    return matched, summary


def _stationary_path(rng, source_length, weeks, block):
    positions = np.arange(weeks)
    restart = rng.random(weeks) < 1 / block
    restart[0] = True
    starts = rng.integers(source_length, size=weeks)
    last_restart = np.maximum.accumulate(np.where(restart, positions, 0))
    return (starts[last_restart] + positions - last_restart) % source_length


def _h2_pvalues(sample, indices, annualization, lags):
    effect, influence = effect_influence(sample[None], "H2", annualization)
    observed = np.abs(effect[0] / hac_se(influence, lags)[0])
    boot_effect, boot_influence = effect_influence(sample[indices], "H2", annualization)
    boot = np.abs((boot_effect - effect) / hac_se(boot_influence, lags))
    valid = np.isfinite(boot)
    if (valid.sum(axis=0) < .99 * len(indices)).any():
        raise ValueError("檢定力模擬有過多無法 studentize 的重抽樣")
    raw_p = (1 + (valid & (boot >= observed)).sum(axis=0)) / (1 + valid.sum(axis=0))
    # Holm 家族依正式 H2 的兩個主比較校正。
    order = np.argsort(raw_p)
    holm = np.empty_like(raw_p)
    holm[order] = np.minimum(1., np.maximum.accumulate(raw_p[order] * np.arange(len(raw_p), 0, -1)))
    return holm, effect[0]


def estimate_power(paired, strategies, settings):
    """模擬週固定權重的 H2，保留效應校準與兩種生成模型。"""
    stats = settings["statistics"]
    config = settings["v10_supplement"]["power"]
    weights = np.array([settings["portfolio"]["weights"][key]["btc"] for key in strategies])
    asset = paired[["stock_return", "btc_return"]].to_numpy()
    annualization = settings["research"]["weeks_per_year"]
    means = asset.mean(axis=0)
    scales = asset.std(axis=0, ddof=1)
    stock, btc = ((asset - means) / scales).T
    observed_rho = np.corrcoef(stock, btc)[0, 1]
    residual = (btc - observed_rho * stock) / np.sqrt(1 - observed_rho**2)
    strategy_returns = paired[[f"{key}_return" for key in ["A", *strategies]]].to_numpy()
    strategy_vol = strategy_returns.std(axis=0, ddof=1) * np.sqrt(annualization)
    observed_declines = strategy_vol[0] - strategy_vol[1:]

    def calibrated_rho(index, decline):
        weight = weights[index]
        stock_risk, btc_risk = scales * np.sqrt(annualization)
        target_risk = stock_risk - decline
        rho = (target_risk**2 - ((1 - weight) * stock_risk)**2 - (weight * btc_risk)**2)
        rho /= 2 * weight * (1 - weight) * stock_risk * btc_risk
        if not -1 < rho < 1 or target_risk <= 0:
            raise ValueError("檢定力情境的波動降幅超出可行範圍")
        return rho

    experiments = {}
    for model in ("empirical_stationary", "iid_normal"):
        for weeks in [len(asset), *config["extended_weeks"]]:
            if model == "iid_normal" and weeks != len(asset):
                continue
            cases = []
            for index, decline in enumerate(observed_declines):
                cases.append(("observed_effect", index, decline, calibrated_rho(index, decline)))
                if weeks == len(asset) and model == "empirical_stationary":
                    cases.extend(("effect_grid", index, pp / 100, calibrated_rho(index, pp / 100))
                                 for pp in config["volatility_decline_grid_pp"])
            if weeks == len(asset):
                cases.extend(("asset_moments", index, np.nan, observed_rho) for index in range(len(weights)))
            experiments[model, weeks] = cases

    rows = []
    for (model, weeks), cases in experiments.items():
        outer_rng = np.random.default_rng(stats["seed"])
        inner_rng = np.random.default_rng(stats["seed"] + 1)
        # 相同資料長度共用內層重抽樣索引，且每份模擬仍獨立重估 HAC。
        hits = np.zeros(len(cases), dtype=int)
        for _ in range(config["simulations"]):
            if model == "empirical_stationary":
                outer = _stationary_path(outer_rng, len(asset), weeks, stats["main_block_weeks"])
                stock_draw, residual_draw = stock[outer], residual[outer]
            else:
                stock_draw, residual_draw = outer_rng.standard_normal((2, weeks))
            indices = paired_indices(inner_rng, weeks, config["bootstrap_draws"],
                                     stats["main_block_weeks"], stats["bootstrap"])
            stock_returns = means[0] + scales[0] * stock_draw
            cached = {}
            for case, (_, index, _, rho) in enumerate(cases):
                if rho not in cached:
                    btc_returns = means[1] + scales[1] * (
                        rho * stock_draw + np.sqrt(1 - rho**2) * residual_draw
                    )
                    returns = np.column_stack([
                        stock_returns, stock_returns[:, None] * (1 - weights) + btc_returns[:, None] * weights,
                    ])
                    cached[rho] = _h2_pvalues(returns, indices, annualization, stats["hac_lags"])
                pvalue, effect = cached[rho]
                hits[case] += pvalue[index] < stats["alpha"] and effect[index] < 0
        for (kind, index, target, rho), count in zip(cases, hits, strict=True):
            power = count / config["simulations"]
            rows.append(dict(
                status="completed_simulation", model=model, scenario=kind, weeks=weeks,
                strategy=strategies[index], target_decline_pp=target * 100, asset_rho=rho,
                simulations=config["simulations"], bootstrap_draws=config["bootstrap_draws"],
                seed=stats["seed"], rejections=int(count), power=power,
                monte_carlo_se=np.sqrt(power * (1 - power) / config["simulations"]),
            ))
    return pd.DataFrame(rows)
