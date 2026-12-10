"""正式日週資料的資產特性與壓力期描述統計。"""

import numpy as np
import pandas as pd
from scipy.stats import norm

ASSETS = {"0050": "stock_return", "BTC": "btc_return"}


def maximum_drawdown(returns):
    """由期初基準 1 起算日頻最大回撤，保留負號。"""
    wealth = np.r_[1.0, (1 + np.asarray(returns)).cumprod()]
    return (wealth / np.maximum.accumulate(wealth) - 1).min()


def summarize(weekly, daily, annualization, period):
    rows = []
    corr = weekly["stock_return"].corr(weekly["btc_return"])
    for asset, field in ASSETS.items():
        returns = weekly[field]
        growth = (1 + returns).prod()
        rows.append({"period": period, "asset": asset, "weeks": len(returns),
                     "mean_weekly_return": returns.mean(), "cumulative_return": growth - 1,
                     "annualized_return": growth ** (annualization / len(returns)) - 1,
                     "annualized_volatility": returns.std(ddof=1) * np.sqrt(annualization),
                     "max_daily_drawdown": maximum_drawdown(daily[field].dropna()),
                     "skewness": returns.skew(), "excess_kurtosis": returns.kurt(),
                     "pearson": corr})
    return rows


def stress_values(sample, count, tail):
    """每次在同一配對樣本內重新選前段左尾，計算條件量與常態基準。"""
    order = np.argsort(sample[:, :, 0], axis=1, kind="stable")[:, :count]
    selected = np.take_along_axis(sample, order[:, :, None], axis=1)
    x, y = selected[:, :, 0], selected[:, :, 1]

    def moments(left, right):
        left = left - left.mean(axis=1, keepdims=True)
        right = right - right.mean(axis=1, keepdims=True)
        covariance = (left * right).mean(axis=1)
        variance = (left ** 2).mean(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            correlation = covariance / np.sqrt(variance * (right ** 2).mean(axis=1))
            beta = covariance / variance
        return correlation, beta

    conditional, beta = moments(x, y)
    overall, _ = moments(sample[:, :, 0], sample[:, :, 1])
    cutoff = norm.ppf(tail)
    inverse_mills = norm.pdf(cutoff) / tail
    truncated_variance = 1 - cutoff * inverse_mills - inverse_mills ** 2
    benchmark = overall * np.sqrt(truncated_variance / (1 - overall ** 2 * (1 - truncated_variance)))
    return np.column_stack([y.mean(axis=1), beta, conditional, benchmark, conditional - benchmark])


def analyze(weekly, daily, settings):
    fields = list(ASSETS.values())
    for data in (weekly, daily.loc[~daily.is_baseline]):
        array = data[fields].to_numpy()
        if data.empty or not np.isfinite(array).all() or (array <= -1).any():
            raise ValueError("正式報酬資料存在未定義或不合法的報酬")
    research, stats = settings["research"], settings["statistics"]
    n, tail = len(weekly), stats["stress_tail"]
    count = int(np.floor(n * tail))
    if count < 3 or not 0 < tail < 1:
        raise ValueError("壓力期樣本數不足")
    full = summarize(weekly, daily, research["weeks_per_year"], "full_sample")
    subperiods = [row for period in settings["portfolio"]["subperiods"]
                  for row in summarize(weekly.loc[weekly.market_period == period],
                                       daily.loc[daily.market_period == period],
                                       research["weeks_per_year"], period)]
    matrix = weekly[fields].rename(columns=dict(zip(fields, ASSETS)))
    rolling = weekly[["week_id", "valuation_date"]].copy()
    window = research["rolling_weeks"]
    rolling["pearson"] = matrix["0050"].rolling(window).corr(matrix["BTC"])
    data = weekly[fields].to_numpy()
    observed = stress_values(data[None, :, :], count, tail)[0]
    # 配對 stationary bootstrap。區塊長度服從幾何分布，樣本末端循環。
    rng = np.random.default_rng(stats["seed"])
    replication_count = stats["replications"]
    simulations = []
    for offset in range(0, replication_count, 256):
        size = min(256, replication_count - offset)
        indices = rng.integers(0, n, size=(size, n))
        restart = rng.random((size, n)) < 1 / stats["main_block_weeks"]
        for column in range(1, n):
            indices[:, column] = np.where(restart[:, column], indices[:, column],
                                          (indices[:, column - 1] + 1) % n)
        simulations.append(stress_values(data[indices], count, tail))
    simulated = np.concatenate(simulations)
    alpha = (1 - stats["confidence"]) / 2
    interval = np.nanquantile(simulated, [alpha, 1 - alpha], axis=0)
    stress = pd.DataFrame({
        "metric": ["btc_mean_weekly_return", "downside_beta", "conditional_pearson",
                   "normal_truncation_pearson", "conditional_minus_benchmark"],
        "estimate": observed, "ci_low": interval[0], "ci_high": interval[1],
        "stress_weeks": count, "confidence": stats["confidence"],
        "valid_bootstrap": np.isfinite(simulated).sum(axis=0),
    })
    # 同值處理仍待確認。先以最差 floor(n×10%) 作描述性排名，並顯示邊界證據。
    stress_sample = weekly.nsmallest(count, "stock_return", keep="first")[
        ["week_id", "valuation_date", *fields]]
    threshold = stress_sample.stock_return.max()
    stress["stock_return_cutoff"] = threshold
    stress["boundary_tie"] = int((weekly.stock_return == threshold).sum()) > 1
    return {"asset_summary": pd.DataFrame(full),
            "correlation_matrix": matrix.corr().rename_axis("asset").reset_index(),
            "covariance_matrix": matrix.cov().rename_axis("asset").reset_index(),
            "rolling_correlation": rolling, "stress_period_analysis": stress,
            "stress_weeks": stress_sample, "subperiod_asset_summary": pd.DataFrame(subperiods)}
