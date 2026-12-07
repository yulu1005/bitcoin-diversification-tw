"""依資料供應者語義解析階段 01 的原始市場樣本。"""

import json
from concurrent.futures import ThreadPoolExecutor
import re
from decimal import Decimal
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import pandas as pd
from bs4 import BeautifulSoup

from src.data_loader import SourceUnavailable
from src.stock_total_return import total_return_from_observations

OUTPUTS = {
    "stock": ("stock/0050_prices.csv", ["date", "open", "high", "low", "close", "volume"]),
    "adjusted": ("stock/0050_adjusted.csv", ["date", "adjusted_close"]),
    "dividend": ("stock/0050_dividends.csv", ["date", "payment_date", "cash_twd"]),
    "split": ("stock/0050_splits.csv", ["date", "old_units", "new_units", "document_url"]),
    "btc_usd": ("crypto/btc_usd_prices.csv", ["date", "valuation_utc", "last_trade_epoch_utc", "seconds_before_cutoff", "price_usd"]),
    "forex": ("forex/usd_twd_rates.csv", ["date", "twd_per_usd"]),
    "risk_free": ("risk_free/risk_free_rates.csv", ["date", "effective_date", "floating_percent", "fixed_percent"]),
    "btc_twd": ("crypto/btc_twd_prices.csv", ["date", "valuation_utc", "bucket_start_utc", "bucket_end_utc", "open", "high", "low", "close", "volume"]),
}


def local_date(value: str) -> str:
    """將西元或民國來源日期轉為 ISO 日期。"""
    year, month, day = (int(component) for component in re.split(r"[-/]", value.strip()))
    return date(year + 1911 if year < 1911 else year, month, day).isoformat()


def number(value: str) -> float:
    return float(str(value).replace(",", "").strip())


def parse_stock(body: bytes) -> list:
    payload = json.loads(body)
    if payload.get("stat") != "OK":
        raise SourceUnavailable(str(payload.get("stat", "TWSE 回應缺少狀態")))
    fields = payload["fields"]
    indices = [fields.index(title) for title in ("日期", "開盤價", "最高價", "最低價", "收盤價", "成交股數")]
    return [[local_date(row[indices[0]]), *(number(row[index]) for index in indices[1:])]
            for row in payload["data"]]


def parse_dividends(body: bytes) -> list:
    rows = []
    for tr in BeautifulSoup(body, "html.parser").select("tr"):
        cols = [td.get_text(" ", strip=True) for td in tr.select("td")]
        if len(cols) >= 5 and cols[0] == "0050" and re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", cols[2]):
            rows.append([local_date(cols[2]), local_date(cols[3]) if "/" in cols[3] else "", number(cols[4])])
    return rows


def parse_forex(body: bytes) -> list:
    rows = []
    for tr in BeautifulSoup(body, "html.parser").select("tr"):
        cols = [cell.get_text(" ", strip=True) for cell in tr.select("td, th")]
        if len(cols) == 2 and re.fullmatch(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}", cols[0]):
            rows.append([local_date(cols[0]), number(cols[1])])
    return rows


def cbc_deposit_query(source: dict, end: date, label: str) -> dict:
    """使用央行牌告利率網的銀行、期別與額度篩選條件。"""
    fields = {"銀行名稱": "臺灣銀行", "利率項目": "定期存款", "利率項目代碼": "30",
              "性質": label, "存期": "1年", "額度": "一般"}
    return {"_range": {"values": [{"key": key, "value": [value]} for key, value in fields.items()]},
            "BeginDate": source["history_start"], "EndDate": end.strftime("%Y/%m/%d"), "RateSort": None}


def parse_cbc_deposit(body: bytes, label: str) -> dict:
    """保留央行公布的利率異動及生效日期，分開解析固定與機動。"""
    payload = json.loads(body)
    if isinstance(payload, str):
        payload = json.loads(payload)
    title = payload["datatitle"]
    if not all(tag in title for tag in ("[臺灣銀行]", "[定期存款]", f"[{label}利率]", "[1年]", "[一般]")):
        raise SourceUnavailable("央行利率查詢回應與臺銀一年期一般定存條件不符")
    rows = {}
    for effective, rate in payload["data"]:
        day = local_date(effective)
        value = number(rate)
        if day in rows and rows[day] != value:
            raise SourceUnavailable(f"央行於 {day} 回應了互異的同日利率")
        rows[day] = value
    if not rows:
        raise SourceUnavailable("央行定存查詢未回應利率異動")
    return rows

def parse_candles(body: bytes, day: str, cutoff: datetime, start: datetime, granularity: int, coinbase: bool) -> list:
    """保留查詢窗內已完成的時間桶，包括交易量為零的原始觀測。"""
    rows = []
    for item in json.loads(body):
        if coinbase:
            stamp, low, high, opening, closing, volume = item
        else:
            stamp, opening, high, low, closing, volume = item
        left = datetime.fromtimestamp(stamp, timezone.utc)
        right = left + timedelta(seconds=granularity)
        if start <= left and right <= cutoff:
            rows.append([day, cutoff.isoformat(), left.isoformat(), right.isoformat(),
                         opening, high, low, closing, volume])
    return rows


def collect(snapshot, settings: dict, sources: dict, start: date, end: date, *, kraken, rate_snapshot, probe: bool, token: str) -> tuple[dict, list]:
    """蒐集指定範圍的來源回應，隔離各來源失敗並核對日期覆蓋。"""
    options = settings["download"]
    reports = []
    data = {}
    failures = {}
    windows = {}

    def request(name, url, parser, params=None, secret="", fallback=None):
        try:
            return parser(snapshot.get(name, url, params, secret))
        except (SourceUnavailable, ValueError, KeyError, TypeError, IndexError) as error:
            failures.setdefault(name, []).append(str(error))
            return [] if fallback is None else fallback

    stock = sources["stock"]
    month_starts = pd.period_range(start, end, freq="M").to_timestamp()
    stock_rows = []
    for month in month_starts:
        rows = request("stock", stock["api"], parse_stock,
                       {"date": month.strftime("%Y%m%d"), "stockNo": stock["symbol"], "response": "json"})
        if not rows:
            rows = request("stock", stock["api"], parse_stock,
                           {"date": month.replace(day=15).strftime("%Y%m%d"),
                            "stockNo": stock["symbol"], "response": "json"})
        stock_rows.extend(row for row in rows if row[0][:7] == month.strftime("%Y-%m"))
    data["stock"] = stock_rows

    data["dividend"] = request("dividend", stock["dividend_api"], parse_dividends,
                               {"startDate": start.year, "endDate": end.year, "stkNo": stock["symbol"]})
    split = stock["split"]
    # 本列為證交所公告手工轉錄，URL 保留於輸出供追溯。
    data["split"] = [[split["resumption"], 1, split["new_units"], split["document_url"]]]
    if stock.get("adjusted_method") == "twse_ex_date_reinvested":
        try:
            uncertain = [name for name in ("dividend", "split") if failures.get(name)]
            if uncertain or (not probe and not data["dividend"]):
                raise ValueError("正式重建需要完成公司行動下載")
            observations = [
                [dict(zip(OUTPUTS[name][1], row, strict=True)) for row in data[name]
                 if str(start) <= row[0] <= str(end)]
                for name in ("stock", "dividend", "split")
            ]
            index = total_return_from_observations(*observations)
            data["adjusted"] = [[row["date"], row["adjusted_close"]] for row in index]
        except (ValueError, ArithmeticError) as error:
            data["adjusted"] = []
            failures.setdefault("adjusted", []).append(str(error))
    else:
        query = {"dataset": stock["adjusted_dataset"], "data_id": stock["symbol"],
                 "start_date": str(start), "end_date": str(end)}
        data["adjusted"] = request("adjusted", stock["adjusted_api"],
                                   lambda body: [[r["date"], r["close"]] for r in json.loads(body)["data"]],
                                   query, token) if token else []
        if not token:
            failures["adjusted"] = ["FinMind 還原資料需要具相應權限的 FINMIND_TOKEN"]

    forex = sources["forex"]
    annual = request("forex", forex["url"],
                     lambda body: [urljoin(forex["url"], a["href"]) for a in
                                   BeautifulSoup(body, "html.parser").select("a[href]") if any(
                                       f"{year}年" in a.get_text(" ", strip=True)
                                       for year in range(start.year, end.year + 1)
                                   ) and "日資料" in a.get_text(" ", strip=True)])
    data["forex"] = []
    for link in dict.fromkeys(annual):
        data["forex"].extend(request("forex", link, parse_forex))
    archive_end = max((row[0] for row in data["forex"]), default=str(start))
    if archive_end < str(end):
        for page in range(1, forex["latest_page_limit"] + 1):
            current = request("forex", forex["latest_url"].format(page=page), parse_forex)
            data["forex"].extend(current)
            if not current or min(row[0] for row in current) <= archive_end:
                break
    selected = sorted({row[0] for row in stock_rows if str(start) <= row[0] <= str(end)})
    # 依真實 0050 交易日取樣。交易日清單缺漏時不改用一般工作日。
    if probe and len(selected) > options["probe_valuation_dates"]:
        samples = options["probe_valuation_dates"]
        selected = [selected[round(i * (len(selected) - 1) / (samples - 1))]
                    for i in range(samples)]
    data["risk_free"] = []
    rate_source = sources["risk_free"]
    history = {}
    for label in ("機動", "固定"):
        try:
            body = rate_snapshot.get(
                "risk_free_cbc", rate_source["cbc_api"],
                payload=cbc_deposit_query(rate_source, date.fromisoformat(settings["research"]["end"]), label),
                referer=rate_source["cbc_referer"],
            )
            points = parse_cbc_deposit(body, label)
            baseline = max((day for day in points if day < str(start)), default=None)
            if baseline is None and str(start) not in points:
                raise SourceUnavailable(f"央行未提供研究起日可用的{label}利率基準")
            history[label] = {day: value for day, value in points.items()
                              if day == baseline or str(start) <= day <= str(end)}
        except (SourceUnavailable, ValueError, KeyError, TypeError) as error:
            failures.setdefault("risk_free", []).append(str(error))
            history[label] = {}
    for day in sorted(history["機動"].keys() | history["固定"].keys()):
        data["risk_free"].append([day, day, history["機動"].get(day), history["固定"].get(day)])
    def valuation_cutoff(day):
        local = datetime.combine(date.fromisoformat(day), time.fromisoformat(settings["research"]["valuation_time"]),
                                 tzinfo=ZoneInfo(settings["research"]["timezone"]))
        return local.astimezone(timezone.utc)

    data["btc_usd"] = []
    kraken_coverage = {}
    max_staleness = settings["research"]["bitcoin_max_staleness_seconds"]
    for day in selected:
        cutoff = valuation_cutoff(day)
        try:
            status, last_time, age, price, pages, error = kraken.at_cutoff(cutoff)
        except (SourceUnavailable, ValueError, KeyError, TypeError, IndexError) as exc:
            status, last_time, age, price, pages, error = "query_failed", "", "", "", None, str(exc)
        if status == "verified":
            if 0 < Decimal(age) <= max_staleness:
                data["btc_usd"].append([day, cutoff.isoformat(), last_time, age, price])
                status = "within_staleness_limit"
            else:
                status = "outside_staleness_limit"
        if status != "within_staleness_limit":
            failures.setdefault("btc_usd", []).append(error or status)
        kraken_coverage[day] = (status, age, pages)

    data["btc_twd"] = []
    source = sources["btc_twd"]
    step = source["granularity_seconds"]

    def fetch_window(day):
        cutoff = valuation_cutoff(day)
        beginning = cutoff - timedelta(seconds=options["lookback_minutes"] * 60)
        params = {"market": source["market"], "period": step // 60,
                  "limit": options["lookback_minutes"], "timestamp": int(beginning.timestamp())}
        return request("btc_twd", source["api"], lambda body: parse_candles(
            body, day, cutoff, beginning, step, False), params, fallback=False)

    # 小批查詢可在連續整批無資料後停下，避免反覆打到失效端點。
    workers = options["crypto_workers"]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for offset in range(0, len(selected), workers):
            batch = selected[offset:offset + workers]
            rows = list(pool.map(fetch_window, batch))
            for day, window in zip(batch, rows, strict=True):
                windows[day] = window is not False
                if window:
                    data["btc_twd"].extend(window)
            if len(batch) == workers and all(window is False for window in rows):
                break
    frames = {}
    for name, (_, columns) in OUTPUTS.items():
        frame = pd.DataFrame(data[name], columns=columns)
        if name != "risk_free":
            frame = frame.loc[frame.date.between(str(start), str(end))]
        frames[name] = frame.drop_duplicates().sort_values(
            ["date", "bucket_start_utc"] if name == "btc_twd" else ["date"],
            kind="stable", ignore_index=True)
        result = frames[name]
        errors = sorted(failures.get(name, []))
        status = "unavailable" if result.empty else "partial" if errors else "collected"
        reports.append(dict(source=name, status=status, rows=len(result), first_date=result.date.min(),
                            last_date=result.date.max(), errors=len(errors),
                            first_error=errors[0] if errors else "", scope="probe" if probe else "research_range"))
    gaps = [
        dict(source="btc_usd", date=day, status=status, seconds_before_cutoff=age, pages=pages)
        for day, (status, age, pages) in kraken_coverage.items()
    ]
    available = frames["btc_twd"]
    traded = available.loc[pd.to_numeric(available.volume) > 0].drop_duplicates("date", keep="last").set_index("date")
    for day in selected:
        status = {None: "not_attempted", False: "query_failed",
                  True: "no_positive_volume_bucket"}[windows.get(day)]
        if day in traded.index:
            latest = traded.loc[day]
            status = "cutoff_bucket" if latest.bucket_end_utc == latest.valuation_utc else "earlier_bucket_candidate"
        gaps.append(dict(source="btc_twd", date=day, status=status,
                         seconds_before_cutoff="", pages=""))
    frames["valuation_coverage"] = pd.DataFrame(
        gaps, columns=["source", "date", "status", "seconds_before_cutoff", "pages"])
    observed_months = frames["stock"].date.str.slice(0, 7).value_counts()
    frames["stock_month_coverage"] = pd.DataFrame(
        [(month.strftime("%Y-%m"), int(observed_months.get(month.strftime("%Y-%m"), 0)))
         for month in month_starts],
        columns=["month", "observed_trading_days"],
    )
    return frames, reports
