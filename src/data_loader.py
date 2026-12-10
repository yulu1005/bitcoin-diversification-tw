"""下載、封存及重播市場來源的 HTTP 回應。"""

import hashlib
from http.client import HTTPException
import json
import logging
import ssl
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def request_identity(url: str, payload: dict | None) -> tuple[str, bytes | None]:
    """GET 延用原有識別碼，POST 將標準化 JSON 納入快照識別。"""
    body = None if payload is None else json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    identity = url.encode() if body is None else b"POST\n" + url.encode() + b"\n" + body
    return hashlib.sha256(identity).hexdigest(), body


class SourceUnavailable(RuntimeError):
    """可在來源覆蓋報告中記錄的查詢失敗。"""


class Snapshot:
    """將查詢及回應綁定至固定的資料快照。"""

    def __init__(self, directory: Path, fetch: bool, options: dict):
        self.directory = directory
        self.fetch = fetch
        self.options = options
        self.records = []

    def get(self, source: str, url: str, params: dict | None = None, token: str = "", *, payload: dict | None = None, referer: str = "") -> bytes:
        """取得單一查詢的原始回應，或重播既有快照。"""
        if params:
            url = f"{url}?{urlencode(sorted(params.items()))}"
        key, request_body = request_identity(url, payload)
        folder = self.directory / source
        path = folder / f"{key}.json"
        body_path = folder / f"{key}.body"
        if path.is_file():
            record = json.loads(path.read_text(encoding="utf-8"))
        elif not self.fetch:
            record = dict(url=url, status="missing_snapshot", retrieved_at="", sha256="", error="查詢未保存於快照")
        else:
            folder.mkdir(parents=True, exist_ok=True)
            record = dict(url=url, status="error", retrieved_at="", sha256="", error="")
            headers = {"User-Agent": "bitcoin-diversification-tw/0.1 (academic research)"}
            if request_body is not None:
                headers.update({"Content-Type": "application/json", "X-Requested-With": "XMLHttpRequest"})
            if referer:
                headers["Referer"] = referer
            if token:
                headers["Authorization"] = f"Bearer {token}"
            for attempt in range(self.options["attempts"]):
                try:
                    time.sleep(self.options["delay_seconds"])
                    with urlopen(Request(url, data=request_body, headers=headers), timeout=self.options["timeout_seconds"]) as response:
                        body = response.read()
                    body_path.write_bytes(body)
                    record.update(status="ok", sha256=hashlib.sha256(body).hexdigest(), error="")
                    break
                except (OSError, HTTPException) as error:
                    record["error"] = str(error)
                    if isinstance(error, HTTPError) and error.code < 500 and error.code != 429:
                        break
                    if isinstance(getattr(error, "reason", None), ssl.SSLCertVerificationError):
                        break
                    time.sleep(2 ** attempt)
            record["retrieved_at"] = datetime.now(timezone.utc).isoformat()
            path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        self.records.append(dict(source=source, response_key=key,
                                 request_json=request_body.decode() if request_body is not None else "", **record))
        if record["status"] != "ok":
            logging.warning("%s: %s", source, record["error"])
            raise SourceUnavailable(record["error"])
        body = body_path.read_bytes()
        if hashlib.sha256(body).hexdigest() != record["sha256"]:
            raise ValueError(f"快照雜湊不符：{source}/{key}")
        return body
