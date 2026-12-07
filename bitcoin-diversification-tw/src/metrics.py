"""以正式淨值與配對週利率計算描述性績效。"""

import numpy as np
import pandas as pd


def evaluate(weekly, rates, daily_by_strategy, settings):
    """回傳績效、相對基準差異、共同估值回撤與成本表。"""
    keys = ["week_id", "valuation_date"]
    paired = weekly.merge(rates[keys + ["risk_free_return"]], on=keys, how="left", validate="one_to_one")
    if paired.empty or len(paired) != len(rates) or paired.risk_free_return.isna().any():
        raise ValueError("週估值日期或無風險報酬無法完整配對")
    annualization = settings["research"]["weeks_per_year"]
    config = settings["portfolio"]
    initial = config["initial_twd"]
    rows, drawdowns, costs = [], [], []
    for name, daily in daily_by_strategy.items():
        nav = daily.portfolio_value
        returns = paired[f"{name}_return"]
        if (len(daily) < 2 or len(returns) < 2 or not daily.date.is_monotonic_increasing
                or daily.date.duplicated().any() or not np.isfinite(nav).all() or (nav <= 0).any()
                or not np.isfinite(returns).all() or (returns <= -1).any()):
            raise ValueError(f"{name} 的回測輸入無效")
        years = (daily.date.iloc[-1] - daily.date.iloc[0]).days / 365.25
        growth = nav.iloc[-1] / initial
        if not np.isclose((1 + returns).prod(), growth, rtol=1e-10, atol=1e-12):
            raise ValueError(f"{name} 週報酬與日淨值無法核對")
        peak = nav.cummax().clip(lower=initial)
        drawdown = nav / peak - 1
        excess = returns - paired.risk_free_return
        excess_sd = excess.std(ddof=1)
        cost = daily.transaction_cost.sum()
        rows.append(dict(strategy=name, btc_weight=config["weights"][name]["btc"], weeks=len(returns),
                         ending_nav=nav.iloc[-1], cumulative_return=growth - 1,
                         annualized_return=growth ** (1 / years) - 1,
                         annualized_volatility=returns.std(ddof=1) * np.sqrt(annualization),
                         max_drawdown_at_common_valuation=drawdown.min(),
                         max_drawdown_date=daily.date.loc[drawdown.idxmin()],
                         sharpe_ratio=excess.mean() / excess_sd * np.sqrt(annualization) if excess_sd else np.nan,
                         cumulative_cost_twd=cost))
        drawdowns.append(pd.DataFrame({"strategy": name, "date": daily.date, "nav": nav,
                                      "running_peak": peak, "drawdown": drawdown}))
        entry_cost = daily.loc[daily.is_entry, "transaction_cost"].sum()
        costs.append(dict(strategy=name, entry_cost_twd=entry_cost,
                          rebalance_cost_twd=cost - entry_cost, cumulative_cost_twd=cost))
    summary = pd.DataFrame(rows)
    baseline = summary.set_index("strategy").loc["A"]
    comparisons = summary[["strategy", "btc_weight"]].copy()
    for field in ("annualized_volatility", "sharpe_ratio", "max_drawdown_at_common_valuation"):
        comparisons[f"{field}_minus_A"] = summary[field] - baseline[field]
    return {"performance_summary": summary, "risk_comparison": comparisons,
            "drawdown_series": pd.concat(drawdowns, ignore_index=True),
            "transaction_cost_summary": pd.DataFrame(costs)}
