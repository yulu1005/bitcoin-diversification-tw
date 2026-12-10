"""依共同估值日模擬部位漂移與事前可執行的月再平衡。"""

import numpy as np
import pandas as pd

from src.transaction_cost import self_financed_trade, transaction_costs


def simulate(prices, weekly, settings, fees, *, rebalance=True):
    """以期初共同估值建倉，成本自資產扣除，週報酬由日淨值推導。"""
    config = settings["portfolio"]
    initial = config["initial_twd"]
    marks = prices[["stock_total_return_index", "btc_twd"]].to_numpy()
    dates = prices.date
    if (len(prices) < 2 or not np.isfinite(marks).all() or (marks <= 0).any() or
            not dates.is_monotonic_increasing or dates.duplicated().any() or
            not prices.is_baseline.iloc[0] or prices.is_baseline.sum() != 1):
        raise ValueError("共同估值資料缺少基準或存在無效日期／價格")
    months = dates.dt.to_period("M")
    # 樣本末端之後的交易不存在，研究期前基準也不發出月末訊號。
    schedule = {dates.iloc[i + 1]: dates.iloc[i] for i in range(1, len(dates) - 1)
                if rebalance and months.iloc[i] != months.iloc[i + 1]}
    outputs, ledger, daily_costs = {}, [], []
    week_output = weekly[["week_id", "valuation_date", "is_carried_forward", "is_partial"]].copy()

    for strategy, weights in config["weights"].items():
        target = np.array([weights["stock"], weights["btc"]])
        positions = np.zeros(2)
        cash, previous, cumulative = initial, initial, 0.0
        rows = []
        for i, day in enumerate(dates):
            if i:
                positions = positions * (marks[i] / marks[i - 1])
            funding = positions.sum() + cash
            before_weight = positions[1] / funding
            event = "entry" if i == 0 else "rebalance" if day in schedule else ""
            costs = transaction_costs((0, 0), fees)
            if event:
                positions, cash, trades, costs = self_financed_trade(
                    positions, cash, target, fees, config["cost_solver_tolerance_twd"]
                )
                ledger.append(dict(strategy=strategy, date=day, event=event,
                                   signal_date=schedule.get(day, pd.NaT), pre_trade_nav=funding,
                                   post_trade_nav=positions.sum() + cash, stock_trade_twd=trades[0],
                                   btc_trade_twd=trades[1], btc_weight_before=before_weight,
                                   btc_weight_after=positions[1] / (positions.sum() + cash),
                                   cash_after=cash, transaction_cost=sum(costs.values())))
            cost = sum(costs.values())
            cumulative += cost
            value = positions.sum() + cash
            if min(*positions, cash) < 0 or abs(value + cost - funding) > config["cost_solver_tolerance_twd"]:
                raise ArithmeticError("每日資金或持倉核對失敗")
            rows.append(dict(date=day, strategy=strategy, portfolio_value=value, stock_value=positions[0],
                             btc_value=positions[1], cash=cash,
                             stock_weight=positions[0] / value, btc_weight=positions[1] / value,
                             target_stock_weight=target[0], target_btc_weight=target[1],
                             daily_return=value / previous - 1, transaction_cost=cost,
                             cumulative_cost=cumulative, is_rebalance=event == "rebalance", is_entry=i == 0))
            daily_costs.append(dict(date=day, strategy=strategy, **costs, total_cost=cost))
            previous = value
        frame = pd.DataFrame(rows)
        outputs[f"strategy_{strategy}_daily"] = frame
        value = week_output.valuation_date.map(frame.set_index("date").portfolio_value)
        if value.isna().any():
            raise ValueError("週估值日期缺少日淨值")
        week_output[f"{strategy}_return"] = value / value.shift(1, fill_value=initial) - 1
    outputs.update(portfolio_weekly_returns=week_output, rebalance_records=pd.DataFrame(ledger),
                   transaction_costs=pd.DataFrame(daily_costs))
    return outputs
