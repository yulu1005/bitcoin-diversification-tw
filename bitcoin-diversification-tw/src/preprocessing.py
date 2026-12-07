"""依共同估值時點建構日、週價格與報酬，保留來源時間及缺口。"""

import hashlib
import json
from pathlib import Path

import pandas as pd

from src.market_download import OUTPUTS


def require_validated_inputs(raw: Path, report: Path) -> None:
    """確認 02 已驗收且 03 所讀的市場檔案與驗收輸入相同。"""
    summary = json.loads(report.read_text(encoding="utf-8"))
    if summary.get("stage_03_ready") is not True:
        raise ValueError("02 尚未通過：" + "、".join(summary.get("blocking_checks", [])))
    for name in ("stock", "adjusted", "btc_usd", "forex", "risk_free"):
        filename, _ = OUTPUTS[name]
        actual = hashlib.sha256((raw / filename).read_bytes()).hexdigest()
        if actual != summary["input_sha256"].get(filename):
            raise ValueError(f"輸入 {filename} 在 02 之後變更，請重跑驗收")


def prepare_market_data(raw: Path, settings: dict, *, rate_variant: str | None,
                        include_partial_weeks: bool) -> dict:
    """產出日、週共同估值與小數報酬；預覽同時保留固定和機動利率。"""
    research = settings["research"]
    start, end = pd.Timestamp(research["start"]), pd.Timestamp(research["end"])
    weeks_per_year = research["weeks_per_year"]

    def read(name):
        filename, _ = OUTPUTS[name]
        return pd.read_csv(raw / filename, parse_dates=["date"])

    stock = read("stock").loc[:, ["date", "close"]].rename(columns={"close": "stock_close_twd"})
    adjusted = read("adjusted").rename(columns={"adjusted_close": "stock_total_return_index"})
    btc = read("btc_usd").rename(columns={"price_usd": "btc_usd"})
    fx = read("forex").rename(columns={"date": "fx_quote_date", "twd_per_usd": "usd_twd"})
    prices = stock.merge(adjusted, on="date", how="left", validate="one_to_one")
    prices = prices.merge(btc, on="date", how="left", validate="one_to_one").sort_values("date")
    baseline = prices.loc[prices.date.lt(start), "date"].max()
    if pd.isna(baseline):
        raise ValueError("缺少研究起日前共同估值基準")
    daily = pd.merge_asof(
        prices.loc[prices.date.between(baseline, end)], fx.sort_values("fx_quote_date"),
        left_on="date", right_on="fx_quote_date", allow_exact_matches=False,
    )
    if daily[["stock_total_return_index", "btc_usd", "usd_twd"]].isna().any().any():
        raise ValueError("至少一個共同交易日缺少正式還原價、BTC 或估值前匯率")
    daily["btc_twd"] = daily.btc_usd * daily.usd_twd
    daily["is_baseline"] = daily.date.eq(baseline)

    def market_period(dates):
        output = pd.Series(pd.NA, index=dates.index, dtype="string")
        for period, (first, last) in settings["portfolio"]["subperiods"].items():
            output.loc[dates.between(pd.Timestamp(first), pd.Timestamp(last))] = period
        return output

    daily["market_period"] = market_period(daily.date)
    price_columns = {"stock_total_return_index": "stock_return", "btc_twd": "btc_return"}
    daily_returns = daily[["date", "is_baseline", "market_period"]].copy()
    daily_returns[list(price_columns.values())] = daily[list(price_columns)].pct_change(fill_method=None)

    valuations = daily.loc[~daily.is_baseline].copy()
    last = valuations.groupby(valuations.date.dt.to_period("W-SUN"), sort=True).tail(1)
    last = last.assign(week=last.date.dt.to_period("W-SUN")).set_index("week")
    weeks = pd.period_range(start, end, freq="W-SUN", name="week")
    weekly = last.reindex(weeks)
    carried = weekly.date.isna()
    weekly = weekly.ffill()
    first_observed = first_missing_weeks(weekly.date)
    if first_observed:
        for column in last.columns:
            weekly.loc[weeks[:first_observed], column] = daily.iloc[0][column]
    weekly = weekly.rename(columns={"date": "valuation_date"})
    weekly.insert(0, "week_id", [f"{day.isocalendar().year}-W{day.isocalendar().week:02d}"
                                 for day in weeks.start_time])
    weekly.insert(1, "week_start", weeks.start_time)
    weekly.insert(2, "week_end", weeks.end_time.normalize())
    weekly["is_carried_forward"] = carried
    weekly["is_partial"] = (weekly.week_start < start) | (weekly.week_end > end)
    weekly["market_period"] = market_period(weekly.week_end.clip(upper=end))
    weekly = weekly.drop(columns="is_baseline").reset_index(drop=True)

    weekly_returns = weekly[["week_id", "week_start", "week_end", "valuation_date",
                             "market_period", "is_carried_forward", "is_partial"]].copy()
    for price_column, output in price_columns.items():
        anchor = weekly[price_column].shift(1)
        anchor.iloc[0] = daily.iloc[0][price_column]
        weekly_returns[output] = weekly[price_column] / anchor - 1

    rate_history = read("risk_free").drop(columns="date")
    rate_history["effective_date"] = pd.to_datetime(rate_history.effective_date)
    rates = pd.merge_asof(
        weekly[["week_id", "week_start"]], rate_history.sort_values("effective_date"),
        left_on="week_start", right_on="effective_date", allow_exact_matches=False,
    )
    if rates[["fixed_percent", "floating_percent"]].isna().any().any():
        raise ValueError("至少一週缺少週初前已生效的臺銀利率")
    for kind in ("fixed", "floating"):
        rates[f"{kind}_weekly_return"] = (1 + rates[f"{kind}_percent"] / 100) ** (1 / weeks_per_year) - 1
        weekly_returns[f"{kind}_weekly_return"] = rates[f"{kind}_weekly_return"]
    if rate_variant is None:
        weekly_returns["risk_free_return"] = pd.NA
    else:
        weekly_returns["risk_free_return"] = rates[f"{rate_variant}_weekly_return"]

    if not include_partial_weeks:
        keep = ~weekly.is_partial
        weekly, weekly_returns, rates = (frame.loc[keep].reset_index(drop=True)
                                         for frame in (weekly, weekly_returns, rates))
    assert (daily.fx_quote_date < daily.date).all()
    assert (rates.effective_date < rates.week_start).all()
    return {"aligned_daily_prices": daily, "aligned_weekly_prices": weekly,
            "daily_returns": daily_returns, "weekly_returns": weekly_returns,
            "weekly_risk_free_rates": rates}


def first_missing_weeks(dates: pd.Series) -> int:
    """取得首筆有效估值以前的無交易週數。"""
    return next((number for number, value in enumerate(dates) if pd.notna(value)), len(dates))
