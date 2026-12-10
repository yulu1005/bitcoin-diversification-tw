"""以 01 封存輸出檢查研究資料，保留錯誤與異常證據。"""

import csv
import hashlib
from bisect import bisect_left
from datetime import datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from src.data_loader import SourceUnavailable
from src.market_download import OUTPUTS, parse_stock

NUMERIC = {
    "stock": "open high low close volume",
    "adjusted": "adjusted_close",
    "dividend": "cash_twd",
    "split": "old_units new_units",
    "btc_usd": "last_trade_epoch_utc seconds_before_cutoff price_usd",
    "forex": "twd_per_usd",
    "risk_free": "floating_percent fixed_percent",
    "btc_twd": "open high low close volume",
}


def utc_time(value):
    """拒絕無時區的時間戳，不以本機時區補值。"""
    instant = datetime.fromisoformat(value)
    if instant.utcoffset() != timedelta(0):
        raise ValueError("時間戳須明示 UTC")
    return instant


def row_errors(frame, check):
    """回傳未通過指定檢查的鍵值。"""
    errors = []
    for row in frame.itertuples(index=False):
        try:
            valid = check(row)
        except (ValueError, TypeError, InvalidOperation):
            valid = False
        if not valid:
            errors.append(str(row.date))
    return errors


def twse_snapshot_days(manifest: Path, root: Path, first_day: str, end: str) -> set:
    """從 01 清冊核對證交所回應雜湊及逐月交易日。"""
    sessions = set()
    with manifest.open(encoding="utf-8", newline="") as stream:
        for record in csv.DictReader(stream):
            if record["source"] != "stock" or record["status"] != "ok":
                continue
            directory = Path(record["snapshot_path"])
            response = root / directory / "stock" / f'{record["response_key"]}.body'
            body = response.read_bytes()
            if hashlib.sha256(body).hexdigest() != record["sha256"]:
                raise ValueError(f"證交所回應雜湊不符：{response.name}")
            sessions.update(row[0] for row in parse_stock(body) if first_day <= row[0] <= end)
    expected_months = {str(month) for month in pd.period_range(first_day, end, freq="M")}
    absent_months = sorted(expected_months - {day[:7] for day in sessions})
    if absent_months:
        raise ValueError(f"官方回應缺少研究月份：{', '.join(absent_months)}")
    return sessions

def audit_data(raw: Path, settings: dict, sources: dict, manifest: Path, root: Path) -> tuple[dict, dict]:
    """回傳品質報告、細部表及階段驗收摘要。"""
    research = settings["research"]
    quality = settings["data_quality"]
    start, end = research["start"], research["end"]
    time_zone = ZoneInfo(research["timezone"])
    cutoff_time = time.fromisoformat(research["valuation_time"])
    cutoff_for = lambda day: datetime.combine(datetime.fromisoformat(day).date(), cutoff_time, time_zone)
    checks, missing, duplicates, split_rows, flags = [], [], [], [], []
    tables, hashes = {}, {}

    def report(name, check, count, description, *, severity="blocked"):
        checks.append((name, check, severity if count else "passed", count, description))

    for name, (file, columns) in OUTPUTS.items():
        path = raw / file
        severity = "warning" if name == "btc_twd" else "blocked"
        if not path.is_file():
            report(name, "input_file", 1, f"缺少 {file}", severity=severity)
            continue
        hashes[file] = hashlib.sha256(path.read_bytes()).hexdigest()
        try:
            frame = pd.read_csv(path, dtype="string")
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as error:
            report(name, "parse_csv", 1, str(error), severity=severity)
            continue
        absent = [column for column in columns if column not in frame]
        report(name, "schema", len(absent), "缺少欄位：" + "、".join(absent) if absent else "必要欄位齊備", severity=severity)
        if absent:
            continue
        report(name, "observations", int(frame.empty), f"原始資料 {len(frame)} 筆", severity=severity)
        blank = frame[columns].isna() | frame[columns].apply(lambda column: column.str.strip().eq(""))
        for column, count in blank.sum().items():
            missing.append((name, column, "blank_cell", "", int(count), len(frame),
                            count / len(frame) if len(frame) else None))
        report(name, "blank_cells", int(blank.sum().sum()), "必要欄位缺值", severity=severity)
        keys = ["date", "bucket_start_utc"] if name == "btc_twd" else ["date"]
        repeated = frame.loc[frame.duplicated(keys, keep=False), keys]
        for key, count in repeated.value_counts(dropna=False).items():
            duplicates.append((name, "|".join(keys), "|".join(map(str, key)), int(count)))
        report(name, "duplicate_key", len(repeated), "按日期或分鐘起點識別重複列", severity=severity)

        malformed = 0
        for column in set(columns) & {"date", "effective_date", "payment_date"}:
            valid = frame[column].str.fullmatch(r"\d{4}-\d{2}-\d{2}", na=False)
            valid &= pd.to_datetime(frame[column], format="%Y-%m-%d", errors="coerce").notna()
            malformed += int((~valid).sum())
        report(name, "date_format", malformed, "ISO 日期格式與日期合法性", severity=severity)
        invalid = 0
        for column in NUMERIC[name].split():
            values = pd.to_numeric(frame[column], errors="coerce")
            nonpositive = values < 0 if column in {"volume", "fixed_percent", "floating_percent"} else values <= 0
            invalid += int((values.isna() | ~np.isfinite(values) | nonpositive).sum())
        report(name, "numeric_values", invalid, "有限數值及正價格／匯率；成交量允許為零", severity=severity)
        if not frame.empty and not (malformed or invalid or blank.to_numpy().any() or len(repeated)):
            tables[name] = frame

    stock = tables.get("stock", pd.DataFrame(columns=["date", "close"]))
    stock_prices = stock.set_index("date")["close"].astype(float).sort_index()
    stock_days = set(stock_prices.index)
    for name in ("btc_usd", "adjusted"):
        frame = tables.get(name)
        days = set(frame.date) if frame is not None else set()
        absent = stock_days - days
        extra = days - stock_days
        missing.extend((name, "date", "missing_stock_session", day, 1, len(stock_days), None) for day in sorted(absent))
        report(name, "stock_session_coverage", len(absent) + len(extra),
               f"對照證交所 0050 原始交易日；缺 {len(absent)} 日、多 {len(extra)} 日")
    report("stock", "study_boundaries", int(not any(day < start for day in stock_days)) +
           int(not stock_days or max(stock_days) != end), "應涵蓋研究前共同估值基準與研究結束交易日")
    for name in ("stock", "btc_twd"):
        if name not in tables:
            continue
        prices = tables[name][["open", "high", "low", "close"]].astype(float)
        invalid = (prices.high < prices[["open", "close", "low"]].max(axis=1)) | (
            prices.low > prices[["open", "close", "high"]].min(axis=1))
        report(name, "ohlc_order", int(invalid.sum()), "檢查日價／分鐘桶高低價範圍",
               severity="warning" if name == "btc_twd" else "blocked")

    def valid_btc(row):
        cutoff = utc_time(row.valuation_utc)
        elapsed = Decimal(int(cutoff.timestamp())) - Decimal(row.last_trade_epoch_utc)
        return (cutoff == cutoff_for(row.date) and elapsed == Decimal(row.seconds_before_cutoff)
                and 0 < elapsed <= research["bitcoin_max_staleness_seconds"])

    if "btc_usd" in tables:
        bad = row_errors(tables["btc_usd"], valid_btc)
        report("btc_usd", "valuation_time", len(bad),
               "逐筆重算 UTC 估值與成交秒差：" + ("、".join(bad) if bad else "皆符合"))
    if "btc_twd" in tables:
        def valid_bucket(row):
            left = utc_time(row.bucket_start_utc)
            right = utc_time(row.bucket_end_utc)
            cutoff = utc_time(row.valuation_utc)
            return (row.date in stock_days and cutoff == cutoff_for(row.date)
                    and right - left == timedelta(seconds=sources["btc_twd"]["granularity_seconds"])
                    and cutoff - timedelta(minutes=settings["download"]["lookback_minutes"]) <= left < right <= cutoff)

        buckets = tables["btc_twd"]
        bad = row_errors(buckets, valid_bucket)
        traded = set(buckets.loc[buckets.volume.astype(float) > 0, "date"])
        report("btc_twd", "minute_boundaries", len(bad), "檢查共同截止及分鐘桶範圍", severity="warning")
        report("btc_twd", "positive_volume_coverage", len(stock_days - traded),
               "無正成交量分鐘桶的估值日，供補充分析判讀", severity="warning")

    alignment = []
    if "forex" in tables:
        fx_dates = sorted(tables["forex"].date)
        for day in sorted(stock_days):
            position = bisect_left(fx_dates, day)
            alignment.append((day, fx_dates[position - 1] if position else "", "prior_published_date" if position else "missing"))
        failed = [day for day, _, status in alignment if status == "missing" and day >= start]
        report("forex", "available_before_valuation", len(failed),
               "央行當日收盤匯率於 13:30 後更新；研究期各日檢查前一已公布報價")
        baseline_available = any(day < start and fx_day for day, fx_day, _ in alignment)
        report("forex", "pre_study_baseline", int(not baseline_available), "至少一個研究前 0050 交易日有此前匯率")
    if "risk_free" in tables:
        rates = tables["risk_free"]
        wrong = rates.date.ne(rates.effective_date).sum()
        dates = sorted(rates.effective_date)
        report("risk_free", "effective_date", int(wrong) + int(not dates or dates[0] > start),
               "核對生效日及研究起始適用基準；固定、機動皆保留，週轉換依 03 設定")

    split = sources["stock"]["split"]
    resume = split["resumption"]
    paused = set(pd.date_range(quality["split_suspension_start"], resume, inclusive="left").strftime("%Y-%m-%d"))
    observed_paused = sorted(paused & stock_days)
    report("stock", "documented_split_suspension", len(observed_paused), "依證交所公告，停牌範圍無 0050 成交日")
    calendar = []
    for ts in pd.date_range(research["raw_start_candidate"], end):
        day = ts.date().isoformat()
        if day in stock_days:
            status = "twse_observed"
        elif day in paused:
            status = "announced_suspension"
        elif ts.weekday() >= 5:
            status = "weekend_without_observation"
        else:
            status = "weekday_without_observation"
        calendar.append((day, status))
    try:
        reference_days = twse_snapshot_days(manifest, root, research["raw_start_candidate"], end)
        hashes["download_manifest.csv"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
        different = stock_days.symmetric_difference(reference_days)
        report("stock", "calendar_reference", len(different),
               f"核對逐月證交所原始回應雜湊；參照 {len(reference_days)} 日，差異 {len(different)} 日"
               + (f"：{', '.join(sorted(different))}" if different else ""))
    except (OSError, ValueError, KeyError, SourceUnavailable) as error:
        report("stock", "calendar_reference", 1, str(error))
    adjusted = tables.get("adjusted")
    adjusted_prices = adjusted.set_index("date")["adjusted_close"].astype(float) if adjusted is not None else pd.Series(dtype=float)
    pre = max((day for day in stock_days if day < resume), default="")
    if pre and resume in stock_days:
        earlier, later = stock_prices[pre], stock_prices[resume]
        factor = split["new_units"]
        verified = "split" in tables and any(
            row.date == resume and float(row.new_units) / float(row.old_units) == factor
            for row in tables["split"].itertuples(index=False)
        )
        normalized = later * factor / earlier - 1
        available = pre in adjusted_prices and resume in adjusted_prices
        adjusted_return = adjusted_prices[resume] / adjusted_prices[pre] - 1 if available else None
        valid = available and abs(adjusted_return - normalized) <= quality["adjustment_return_tolerance"]
        split_rows.append((pre, resume, factor, earlier, later, later / earlier - 1, normalized,
                           adjusted_return, "passed" if valid else "pending_adjusted" if not available else "mismatch"))
        report("split", "official_ratio", int(not verified), "證交所公司行動日期與分割比")
        report("adjusted", "split_adjustment", int(not valid), "還原序列的分割日報酬應與分割調整後價格變動一致")
    else:
        report("stock", "split_price_window", 1, "缺少分割前後原始價格")

    if "dividend" in tables:
        dividends = tables["dividend"]
        bad = row_errors(dividends, lambda row: row.date in stock_days and row.payment_date >= row.date)
        report("dividend", "official_event_dates", len(bad), "除息日應有 0050 交易，發放日不得早於除息日")
        dividend_failures = 0
        previous = dict(zip(stock_prices.index[1:], stock_prices.index[:-1]))
        for row in dividends.itertuples(index=False):
            prior = previous.get(row.date)
            if prior not in adjusted_prices or row.date not in adjusted_prices:
                dividend_failures += 1
                continue
            expected = (stock_prices[row.date] + float(row.cash_twd)) / stock_prices[prior] - 1
            actual = adjusted_prices[row.date] / adjusted_prices[prior] - 1
            if abs(actual - expected) > quality["adjustment_return_tolerance"]:
                dividend_failures += 1
        report("adjusted", "dividend_adjustment", dividend_failures,
               "除息日前後須有還原價並以證交所股息核對報酬；差異作為資產品質驗收項目")

    screening = [("stock", stock_prices)]
    if "btc_usd" in tables:
        prices = tables["btc_usd"].set_index("date")["price_usd"].astype(float).sort_index()
        screening.append(("btc_usd", prices))
    for name, prices in screening:
        changes = prices.pct_change(fill_method=None)
        for day, change in changes[changes.abs() >= quality["return_review_threshold"]].items():
            reason = "announced_split" if name == "stock" and day == resume else "large_observed_return"
            flags.append((name, day, change, reason))
    report("returns", "review_flags", len(flags), "原始極端報酬僅標記，分割事件另列原因", severity="warning")

    frames = {
        "data_quality_report": pd.DataFrame(checks, columns=["source", "check", "status", "count", "detail"]),
        "missing_values": pd.DataFrame(missing, columns=["source", "field", "kind", "date", "count", "denominator", "rate"]),
        "duplicate_records": pd.DataFrame(duplicates, columns=["source", "key_columns", "key", "rows"]),
        "split_validation": pd.DataFrame(split_rows, columns=["pre_date", "resume_date", "split_factor",
            "pre_close", "resume_close", "raw_return", "split_normalized_return", "adjusted_return", "status"]),
        "calendar_validation": pd.DataFrame(calendar, columns=["date", "status"]),
        "fx_availability": pd.DataFrame(alignment, columns=["valuation_date", "prior_fx_date", "status"]),
        "return_flags": pd.DataFrame(flags, columns=["source", "date", "raw_return", "reason"]),
    }
    blocked = [f"{name}.{check}" for name, check, status, _, _ in checks if status == "blocked"]
    summary = {"stage": "02", "status": "blocked" if blocked else "passed",
               "stage_03_ready": not blocked, "blocking_checks": blocked,
               "warnings": [f"{name}.{check}" for name, check, status, _, _ in checks if status == "warning"],
               "stock_sessions": len(stock_days), "input_sha256": hashes}
    return frames, summary
