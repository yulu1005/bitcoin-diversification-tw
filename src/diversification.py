"""雙資產平均變異數分析，以共同週報酬估計共變異數。"""

import numpy as np
import pandas as pd


def evaluate_covariance(stock, btc, cov, weights):
    """以年化變異數求配置曲線、嚴格降波動區間與最低變異數權重。"""
    if not np.isfinite([stock, btc, cov]).all() or min(stock, btc) < 0:
        raise ValueError("變異數與共變異數須為有限有效數值")
    if abs(cov) > np.sqrt(stock * btc) + 1e-12 * max(stock, btc):
        raise ValueError("共變異數矩陣須為半正定")
    weights = np.asarray(weights, dtype=float)
    if not np.isfinite(weights).all() or ((weights < 0) | (weights > 1)).any():
        raise ValueError("BTC 權重須介於 0 和 1")
    curvature = stock + btc - 2 * cov
    slope = 2 * (cov - stock)
    tolerance = np.finfo(float).eps * 8 * max(stock, btc, abs(cov))
    flat = abs(curvature) <= tolerance
    if flat:
        curvature = 0.0
    smaller = slope < -tolerance
    unconstrained = -slope / (2 * curvature) if not flat else np.nan
    optimum = np.clip(unconstrained, 0, 1) if not flat else float(smaller)
    upper_exclusive_root = 2 * unconstrained if not flat else np.inf
    limit = min(1.0, upper_exclusive_root) if smaller else np.nan
    includes_limit = bool(smaller and upper_exclusive_root > 1)
    delta = weights * (slope + weights * curvature)
    variance = stock + delta
    correlation = cov / np.sqrt(stock * btc) if stock > 0 and btc > 0 else np.nan
    threshold = np.sqrt(stock / btc) if btc > 0 else np.nan
    details = dict(stock_volatility=np.sqrt(stock), btc_volatility=np.sqrt(btc),
                   pearson=correlation, correlation_threshold=threshold,
                   threshold_minus_pearson=threshold - correlation,
                   infinitesimal_reduces=smaller, unconstrained_min_weight=unconstrained,
                   long_only_min_weight=optimum, effective_lower=0.0 if smaller else np.nan,
                   effective_upper=limit, effective_upper_inclusive=includes_limit,
                   flat_minimum=bool(flat and abs(slope) <= tolerance),
                   minimum_volatility=np.sqrt(max(0, stock + optimum * (slope + optimum * curvature))))
    return details, pd.DataFrame({"btc_weight": weights,
                                 "annualized_volatility": np.sqrt(np.maximum(0, variance)),
                                 "volatility_minus_stock": np.sqrt(np.maximum(0, variance)) - np.sqrt(stock),
                                 "reduces_volatility": (weights > 0) & smaller &
                                 ((weights < limit) | ((weights == limit) & includes_limit))})


def calculate(samples, settings):
    """同一個正式週樣本估計全期與各市場子期間的理論條件。"""
    fields = ["stock_return", "btc_return"]
    annualization = settings["research"]["weeks_per_year"]
    configs = settings["portfolio"]
    allocations = {key: value["btc"] for key, value in configs["weights"].items()}
    grid = sorted(set(np.linspace(0, 1, 101)) | set(allocations.values()) |
                  set(configs["sensitivity_btc_weights"]))
    rows, curves = [], []
    for period in ["full_sample", *configs["subperiods"]]:
        returns = samples if period == "full_sample" else samples.loc[samples.market_period == period]
        pair = returns[fields]
        if len(pair) < 2 or not np.isfinite(pair.to_numpy()).all():
            raise ValueError(f"{period} 缺少有效配對週報酬")
        matrix = pair.cov(ddof=1).to_numpy() * annualization
        details, curve = evaluate_covariance(matrix[0, 0], matrix[1, 1], matrix[0, 1], grid)
        rows.append(dict(period=period, weeks=len(pair), **details))
        curves.append(curve.assign(period=period))
    combined = pd.DataFrame(rows)
    curve = pd.concat(curves, ignore_index=True)
    selected = curve.loc[curve.btc_weight.isin(allocations.values())].copy()
    selected["strategy"] = selected.btc_weight.map({value: key for key, value in allocations.items()})
    return {
        "diversification_condition": combined.iloc[:1],
        "minimum_variance_weight": combined[["period", "unconstrained_min_weight",
                                             "long_only_min_weight", "minimum_volatility", "flat_minimum"]],
        "theoretical_weight_curve": curve,
        "subperiod_diversification": combined.iloc[1:],
        "configured_allocations": selected,
    }
