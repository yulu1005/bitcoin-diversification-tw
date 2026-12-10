"""配對、置中 studentized 區塊 Bootstrap 推論。"""

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

from src.bootstrap import paired_indices


def effect_influence(sample, metric, annualization):
    """回傳差異及其逐週 delta-method 影響值，方向為策略減 A。"""
    means = sample.mean(axis=1, keepdims=True)
    residual = sample - means
    squares = residual ** 2
    variance = squares.mean(axis=1, keepdims=True)
    if (variance <= 0).any():
        raise ValueError("策略報酬的變異數為零")
    if metric == "H2":
        values = np.log(variance)
        influence = squares / variance - 1
    elif metric == "H3":
        scale = np.sqrt(annualization * (sample.shape[1] - 1) / sample.shape[1])
        values = scale * means / np.sqrt(variance)
        influence = scale * (residual / np.sqrt(variance)
                             - means * (squares - variance) / (2 * variance ** 1.5))
    else:
        raise ValueError(metric)
    return (values[:, 0, 1:] - values[:, 0, :1],
            influence[:, :, 1:] - influence[:, :, :1])


def hac_se(influence, lags):
    """以固定 Bartlett HAC 截尾估計平均影響值的標準誤。"""
    n = influence.shape[1]
    long_run = (influence ** 2).mean(axis=1)
    for lag in range(1, min(lags, n - 1) + 1):
        autocov = (influence[:, lag:] * influence[:, :-lag]).sum(axis=1) / n
        long_run += 2 * (1 - lag / (lags + 1)) * autocov
    return np.sqrt(np.maximum(0, long_run) / n)


def diversification(sample):
    centered = sample - sample.mean(axis=1, keepdims=True)
    stock, btc = (centered ** 2).mean(axis=1).T
    cov = (centered[:, :, 0] * centered[:, :, 1]).mean(axis=1)
    return np.column_stack([(stock - cov) / np.sqrt(stock * btc),
                            (stock - cov) / (stock + btc - 2 * cov)])


def analyze(assets, returns, excess, strategies, settings):
    stats = settings["statistics"]
    n = len(assets)
    if not (len(returns) == len(excess) == n and n >= 20
            and all(np.isfinite(array).all() for array in (assets, returns, excess))):
        raise ValueError("樣本須是完整的同週資產與投組報酬")
    annualization = settings["research"]["weeks_per_year"]
    confidence, draws = stats["confidence"], stats["replications"]
    main = stats["main_block_weeks"]
    if stats.get("studentizer") != "bartlett_hac":
        raise ValueError("正式 08 須確認 Bartlett HAC studentizer")
    lags = stats["hac_lags"]
    if type(lags) is not int or not 0 <= lags < n:
        raise ValueError("HAC 截尾週數超出樣本範圍")
    samples = {"H2": returns, "H3": excess}
    estimates = {}
    for metric, sample in samples.items():
        effect, influence = effect_influence(sample[None], metric, annualization)
        estimates[metric] = effect[0], hac_se(influence, lags)[0]
    baseline_volatility = returns[:, 0].std(ddof=1) * np.sqrt(annualization)
    rows, h1, distributions = [], [], {}
    designs = [("stationary", size) for size in sorted({main, *stats["sensitivity_block_weeks"]})]
    if stats["circular_block_sensitivity"]:
        designs.append(("circular", main))
    for method, block in designs:
        rng = np.random.default_rng(stats["seed"])
        buffers = {metric: [] for metric in samples}
        asset_draws = []
        for offset in range(0, draws, 200):
            indices = paired_indices(rng, n, min(200, draws-offset), block, method)
            asset_draws.append(diversification(assets[indices]))
            for metric, sample in samples.items():
                effect, influence = effect_influence(sample[indices], metric, annualization)
                se = hac_se(influence, lags)
                with np.errstate(divide="ignore", invalid="ignore"):
                    buffers[metric].append((effect - estimates[metric][0]) / se)
        asset_bootstrap = np.concatenate(asset_draws)
        primary = method == "stationary" and block == main
        for idx, name in enumerate(("threshold_minus_pearson", "unconstrained_minimum_variance_weight")):
            points = asset_bootstrap[:, idx]
            low, high = np.quantile(points, [(1-confidence)/2, (1+confidence)/2])
            h1.append(dict(metric=name, method=method, block=block, primary=primary,
                           estimate=diversification(assets[None])[0, idx], ci_low=low, ci_high=high))
        for metric in samples:
            t_bootstrap = np.concatenate(buffers[metric])
            estimate, error = estimates[metric]
            if (error <= 0).any():
                raise ValueError("原始樣本的 HAC 標準誤為零")
            family = []
            for idx, strategy in enumerate(strategies):
                t = estimate[idx] / error[idx]
                boot = t_bootstrap[:, idx]
                boot = boot[np.isfinite(boot)]
                if len(boot) < 0.99 * draws:
                    raise ValueError("過多重抽樣無法 studentize")
                critical = np.quantile(np.abs(boot), confidence)
                low, high = estimate[idx] + np.array([-1, 1]) * critical * error[idx]
                row = dict(hypothesis=metric, strategy=strategy, method=method, block=block,
                           primary=primary, estimate=estimate[idx], standard_error=error[idx],
                           statistic=t, p_value=(1 + (np.abs(boot) >= abs(t)).sum()) / (len(boot) + 1),
                           ci_low=low, ci_high=high, valid_draws=len(boot),
                           hac_lags=lags, verdict_status="formal")
                if metric == "H2":
                    display = baseline_volatility * np.expm1(np.array([estimate[idx], low, high]) / 2)
                    row.update(volatility_difference=display[0], volatility_ci_low=display[1],
                               volatility_ci_high=display[2])
                family.append(row)
                if primary:
                    distributions[f"{metric}_{strategy}"] = boot
            corrected = multipletests([row["p_value"] for row in family], method="holm")[1]
            for row, p_value in zip(family, corrected, strict=True):
                row["holm_p"] = p_value
            for row in family:
                expected_direction = row["estimate"] < 0 if metric == "H2" else row["estimate"] > 0
                row["hypothesis_supported"] = bool(row["holm_p"] <= stats["alpha"] and expected_direction)
            rows.extend(family)
    tests = pd.DataFrame(rows)
    primary = tests.loc[tests.primary].copy()
    power = pd.DataFrame([{"status": "pending_simulation_design",
                           "planned_sample_weeks": stats["power_approximate_sample_weeks"],
                           "pending": "data_generating_process_and_effect_sizes"}])
    return ({"h1_test": pd.DataFrame(h1), "h2_test": primary.query("hypothesis == 'H2'"),
             "h3_test": primary.query("hypothesis == 'H3'"), "confidence_intervals": primary,
             "bootstrap_sensitivity": tests, "power_analysis": power},
            distributions)
