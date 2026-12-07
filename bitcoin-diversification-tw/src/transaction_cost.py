"""把交易成本納入可自籌的目標配置。"""

import numpy as np


def transaction_costs(trades, fees):
    """傳回各項雙向費用與只適用賣出 0050 的交易稅。"""
    stock, btc = trades
    return {
        "stock_commission": abs(stock) * fees["stock_commission"],
        "stock_sell_tax": max(-stock, 0) * fees["stock_sell_tax"],
        "btc_commission": abs(btc) * fees["btc_commission"],
        "btc_spread": abs(btc) * fees["btc_one_way_spread"],
        "fx_cost": abs(btc) * fees["fx_cost"],
    }


def self_financed_trade(current, cash, target, fees, tolerance):
    """以二分搜尋解 post-NAV = pre-NAV - cost，保留非負現金。"""
    current, target = np.array(current, dtype=float), np.array(target, dtype=float)
    if (not np.isfinite(np.r_[current, target, cash, tolerance]).all() or
            (current < 0).any() or (target < 0).any() or cash < 0 or
            abs(target.sum() - 1) > 1e-12 or tolerance <= 0 or
            not all(np.isfinite(value) and 0 <= value < 1 for value in fees.values()) or
            fees["stock_commission"] + fees["stock_sell_tax"] >= 1 or
            fees["btc_commission"] + fees["btc_one_way_spread"] + fees["fx_cost"] >= 1):
        raise ValueError("部位、權重、費率或容許誤差超出有效範圍")
    total = float(current.sum() + cash)
    low, high = 0.0, total
    if sum(transaction_costs(high * target - current, fees).values()) == 0:
        low = high
    else:
        while high - low > min(tolerance, 1e-8):
            value = (low + high) / 2
            if value == low or value == high:
                break
            cost = sum(transaction_costs(value * target - current, fees).values())
            if value + cost <= total:
                low = value
            else:
                high = value
    positions = low * target
    trades = positions - current
    costs = transaction_costs(trades, fees)
    remaining = total - sum(costs.values()) - positions.sum()
    if remaining < -tolerance or remaining > tolerance:
        raise ArithmeticError("再配置未符合資金守恆誤差")
    return positions, float(max(0, remaining)), trades, costs
