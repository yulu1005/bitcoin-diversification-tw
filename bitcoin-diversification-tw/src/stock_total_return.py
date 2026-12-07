"""以證交所原始收盤、股息及分割重建 0050 含息總報酬候選序列。"""

import csv
from decimal import Decimal, localcontext
from pathlib import Path


def build_stock_total_return(stock: Path) -> list[dict]:
    """採除息日收盤再投入，分割日按每舊單位的新單位數換算。"""
    def read(filename):
        with (stock / filename).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    return total_return_from_observations(
        read("0050_prices.csv"), read("0050_dividends.csv"), read("0050_splits.csv")
    )


def total_return_from_observations(price_rows, dividend_rows, split_rows) -> list[dict]:
    """從來源欄位計算序列，讓 01 重播和先前的驗收使用同一公式。"""
    def by_date(rows, source):
        indices = {row["date"]: row for row in rows}
        if len(rows) != len(indices):
            raise ValueError(f"{source} 有重複日期")
        return indices

    prices = by_date(price_rows, "0050 原始價格")
    dividends = by_date(dividend_rows, "0050 股息")
    splits = by_date(split_rows, "0050 分割")
    if not prices:
        raise ValueError("0050 原始價格為空")
    days = sorted(prices)
    if (dividends.keys() | splits.keys()) - prices.keys() or days[0] in dividends or days[0] in splits:
        raise ValueError("公司行動缺少當日或前一交易日收盤價")
    if dividends.keys() & splits.keys():
        raise ValueError("股息與分割同日，須另行確認每單位股息基準")

    rows = []
    with localcontext() as context:
        context.prec = 34
        index = Decimal("100")
        previous = None
        for day in days:
            price = Decimal(str(prices[day]["close"]))
            if not price.is_finite() or price <= 0:
                raise ValueError(f"{day} 收盤價必須為有限正值")
            dividend = Decimal(str(dividends[day]["cash_twd"])) if day in dividends else Decimal(0)
            factor = Decimal(1)
            if day in splits:
                factor = Decimal(str(splits[day]["new_units"])) / Decimal(str(splits[day]["old_units"]))
            if not dividend.is_finite() or dividend < 0 or not factor.is_finite() or factor <= 0:
                raise ValueError(f"{day} 公司行動有無效值")
            change = (price * factor + dividend) / previous - 1 if previous is not None else None
            if change is not None:
                index *= 1 + change
            rows.append({"date": day, "close_twd": str(price), "cash_twd_per_unit": str(dividend),
                         "split_factor": str(factor), "stock_return": "" if change is None else format(change, ".16f"),
                         "adjusted_close": format(index, ".12f")})
            previous = price
    return rows
