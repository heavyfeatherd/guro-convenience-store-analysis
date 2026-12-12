"""Download Seoul trade-area footfall aggregates for 2024–2025.

The Seoul Open API currently documents HTTP only. Use only after weighing the
credential transport risk. The API key is read locally from .env or the process
environment and is never printed or written to output files.
"""
from __future__ import annotations

import csv
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "trade_area_footfall_2024_2025.json"
PROCESSED_PATH = ROOT / "data" / "processed" / "guro_trade_area_footfall_2024_2025_provisional.csv"
CROSSWALK_PATH = ROOT / "data" / "processed" / "guro_area_crosswalk_legacy_boundary.csv"
BASE_URL = "http://openapi.seoul.go.kr:8088"
SERVICE = "VwsmTrdarFlpopQq"
PAGE_SIZE = 1000


def load_key() -> str:
    key = os.environ.get("SEOUL_OPENAPI_KEY", "").strip()
    if key:
        return key
    env_path = ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() == "SEOUL_OPENAPI_KEY":
                return value.strip().strip("\"'")
    raise RuntimeError("SEOUL_OPENAPI_KEY is missing from environment and local .env")


def request_page(key: str, start: int, end: int, quarter: str) -> dict:
    url = f"{BASE_URL}/{key}/json/{SERVICE}/{start}/{end}/{quarter}"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "guro-convenience-store-analysis/0.1", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Do not print exception text: it can include the credential-bearing URL.
        raise RuntimeError(f"API returned HTTP status {exc.code}") from None
    except Exception as exc:
        # Do not print exception text: it can include the credential-bearing URL.
        raise RuntimeError(f"API request failed ({type(exc).__name__})") from None


def main() -> None:
    key = load_key()
    quarters = [f"{year}{quarter}" for year in (2024, 2025) for quarter in range(1, 5)]
    records: list[dict] = []
    quarter_counts: dict[str, int] = {}
    for quarter in quarters:
        first = request_page(key, 1, 1, quarter)
        service = first.get(SERVICE, {})
        result = service.get("RESULT", {})
        code = result.get("CODE")
        total = int(service.get("list_total_count", 0) or 0)
        if code not in ("INFO-000", "INFO-200"):
            raise RuntimeError(f"API error for {quarter}: {code} {result.get('MESSAGE', '')}")
        rows: list[dict] = []
        for start in range(1, total + 1, PAGE_SIZE):
            end = min(start + PAGE_SIZE - 1, total)
            payload = request_page(key, start, end, quarter)
            page_service = payload.get(SERVICE, {})
            page_result = page_service.get("RESULT", {})
            if page_result.get("CODE") not in ("INFO-000", "INFO-200"):
                raise RuntimeError(f"API error for {quarter} page {start}: {page_result.get('CODE')}")
            rows.extend(page_service.get("row", []))
            time.sleep(0.15)
        if len(rows) != total:
            raise RuntimeError(f"Incomplete response for {quarter}: expected {total}, got {len(rows)}")
        records.extend(rows)
        quarter_counts[quarter] = len(rows)
        print(f"{quarter}: {len(rows)} rows")
        time.sleep(0.15)

    retrieved_at = datetime.now(timezone.utc).isoformat()
    raw_doc = {
        "source": "Seoul Commercial District Analysis Service, VwsmTrdarFlpopQq",
        "dataset_url": "https://data.seoul.go.kr/dataList/OA-15568/A/1/datasetView.do",
        "retrieved_at_utc": retrieved_at,
        "periods": quarter_counts,
        "row_count": len(records),
        "rows": records,
    }
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    RAW_PATH.write_text(json.dumps(raw_doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    with CROSSWALK_PATH.open(encoding="utf-8-sig", newline="") as f:
        crosswalk_rows = list(csv.DictReader(f))
    area_codes = {row["TRDAR_CD"].strip() for row in crosswalk_rows}
    code_to_name = {row["TRDAR_CD"].strip(): row["TRDAR_CD_N"].strip() for row in crosswalk_rows}
    guro_rows = [row for row in records if str(row.get("TRDAR_CD", "")).strip() in area_codes]
    if guro_rows:
        fieldnames = list(guro_rows[0]) + ["legacy_crosswalk_name", "spatial_match_status"]
        with PROCESSED_PATH.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in guro_rows:
                writer.writerow({**row, "legacy_crosswalk_name": code_to_name[str(row["TRDAR_CD"]).strip()], "spatial_match_status": "provisional_2023_boundary_code_match"})
    matched_codes = {str(row.get("TRDAR_CD", "")).strip() for row in guro_rows}
    print(f"total_rows={len(records)}")
    print(f"matched_legacy_guro_areas={len(matched_codes)} of {len(area_codes)}")
    print(f"matched_area_quarter_rows={len(guro_rows)}")
    print(f"raw_saved={RAW_PATH.relative_to(ROOT)}")
    if guro_rows:
        print(f"provisional_subset_saved={PROCESSED_PATH.relative_to(ROOT)}")
    print("API key was not printed or written to output files.")


if __name__ == "__main__":
    main()
