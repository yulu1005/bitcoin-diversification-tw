"""逐筆核實 Kraken XBT/USD 在共同估值截止前的成交。"""

import json
import time
from datetime import datetime
from decimal import Decimal

from src.data_loader import SourceUnavailable


def check_day(get_page, cutoff: datetime, lookback: int, max_pages: int) -> tuple:
    """使用 Kraken 游標一直讀到截止時刻，保留嚴格早於截止的最後成交。"""
    end = Decimal(int(cutoff.timestamp()))
    start = end - lookback
    cursor = str(int(start * 10**9) - 1)
    final_trade = None
    for page in range(1, max_pages + 1):
        payload = json.loads(get_page(cursor), parse_float=Decimal)
        if payload["error"]:
            raise SourceUnavailable(", ".join(payload["error"]))
        result = payload["result"]
        trades = result["XXBTZUSD"]
        for price, volume, timestamp, *details in trades:
            if timestamp >= end:
                if final_trade is None:
                    return ("no_trade_in_window", "", "", "", page, "")
                last_time, last_price = final_trade
                return ("verified", str(last_time), str(end - last_time), last_price, page, "")
            if start <= timestamp and Decimal(volume) > 0:
                if final_trade is not None and timestamp < final_trade[0]:
                    raise ValueError("Kraken 成交時間排序異常")
                final_trade = (timestamp, price)
        next_cursor = str(result["last"])
        if not trades or int(next_cursor) <= int(cursor):
            return ("unbracketed", "", "", "", page, "成交游標未前進")
        cursor = next_cursor
    return ("unbracketed", "", "", "", max_pages, "達到單日查詢頁數上限")



class KrakenTrades:
    """從可追溯的快照讀取逐筆成交，網路查詢依 Kraken 建議限速。"""

    def __init__(self, snapshot, config):
        self.snapshot = snapshot
        self.config = config
        self.last_request = 0.0

    def get_page(self, cursor):
        if self.snapshot.fetch:
            delay = self.config["request_interval_seconds"] - (time.monotonic() - self.last_request)
            if delay > 0:
                time.sleep(delay)
            self.last_request = time.monotonic()
        return self.snapshot.get("kraken", self.config["api"], {
            "pair": self.config["pair"], "since": cursor, "count": self.config["page_size"],
        })

    def at_cutoff(self, cutoff):
        config = self.config
        record = check_day(self.get_page, cutoff, config["lookback_seconds"], config["max_pages"])
        if record[0] == "no_trade_in_window":
            record = check_day(self.get_page, cutoff, config["extended_lookback_seconds"], config["max_pages"])
        return record
