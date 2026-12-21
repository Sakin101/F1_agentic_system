"""Jolpica (Ergast) adapter: fetch JSON and turn it into our own tables."""

import logging
import time

import pandas as pd
import requests

from f1_agent.errors import DataUnavailable

logger = logging.getLogger(__name__)

BASE_URL = "https://api.jolpi.ca/ergast/f1"
PAGE_SIZE = 100                          # Jolpica's maximum
MIN_INTERVAL_S = 0.3                     # stay under 4 requests/second
USER_AGENT = "f1-tool-benchmark/0.1"     # Jolpica requires a custom user agent

RESULT_COLUMNS = {
    "position": "Int64", "driver_code": "string", "driver_name": "string",
    "team": "string", "grid": "Int64", "status": "string", "points": "Float64",
    "laps_completed": "Int64", "time_s": "Float64",
    "q1_s": "Float64", "q2_s": "Float64", "q3_s": "Float64", "best_lap_s": "Float64",
}
LAP_COLUMNS = {"driver_code": "string", "lap_number": "Int64",
               "position": "Int64", "lap_time_s": "Float64"}

# session name -> (endpoint, key holding the entries)
RESULT_ENDPOINTS = {
    "Race": ("results", "Results"),
    "Sprint": ("sprint", "SprintResults"),
    "Qualifying": ("qualifying", "QualifyingResults"),
}

_http = requests.Session()
_http.headers["User-Agent"] = USER_AGENT
_last_call = 0.0


def fetch_schedule(year: int) -> list[dict]:
    return _get_all_races(str(year))


def fetch_tables(year: int, round_: int, session_name: str) -> dict[str, pd.DataFrame]:
    """Return {'results': ..., 'laps': ...} in our own column format."""
    endpoint, key = RESULT_ENDPOINTS[session_name]
    entries = [e for race in _get_all_races(f"{year}/{round_}/{endpoint}") for e in race[key]]
    if not entries:
        raise DataUnavailable(f"No {session_name} results for {year} round {round_}")

    results = _frame([_result_row(e) for e in entries], RESULT_COLUMNS)
    if session_name == "Race":
        code_by_id = {e["Driver"]["driverId"]: _driver_code(e["Driver"]) for e in entries}
        laps = _fetch_laps(year, round_, code_by_id)
    else:
        laps = _frame([], LAP_COLUMNS)
    return {"results": results, "laps": laps}


def to_seconds(text: str | None) -> float | None:
    """'1:27.117' -> 87.117, '1:31:21.123' -> 5481.123, '' or None -> None."""
    if not text:
        return None
    seconds = 0.0
    for part in text.split(":"):
        seconds = seconds * 60 + float(part)
    return seconds


def _fetch_laps(year: int, round_: int, code_by_id: dict[str, str]) -> pd.DataFrame:
    rows = [
        {
            "driver_code": code_by_id.get(t["driverId"], t["driverId"]),
            "lap_number": int(lap["number"]),
            "position": int(t["position"]),
            "lap_time_s": to_seconds(t["time"]),
        }
        for race in _get_all_races(f"{year}/{round_}/laps")
        for lap in race["Laps"]
        for t in lap["Timings"]
    ]
    return _frame(rows, LAP_COLUMNS)


def _result_row(e: dict) -> dict:
    driver = e["Driver"]
    return {
        "position": int(e["position"]),
        "driver_code": _driver_code(driver),
        "driver_name": f'{driver["givenName"]} {driver["familyName"]}',
        "team": e["Constructor"]["name"],
        "grid": int(e["grid"]) if "grid" in e else None,
        "status": e.get("status"),
        "points": float(e["points"]) if "points" in e else None,
        "laps_completed": int(e["laps"]) if "laps" in e else None,
        "time_s": int(e["Time"]["millis"]) / 1000 if "millis" in e.get("Time", {}) else None,
        "q1_s": to_seconds(e.get("Q1")),
        "q2_s": to_seconds(e.get("Q2")),
        "q3_s": to_seconds(e.get("Q3")),
        "best_lap_s": to_seconds(e.get("FastestLap", {}).get("Time", {}).get("time")),
    }


def _driver_code(driver: dict) -> str:
    # Older seasons can lack `code`; fall back to the first three letters of the surname.
    return driver.get("code") or driver["familyName"][:3].upper()


def _frame(rows: list[dict], columns: dict[str, str]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=list(columns)).astype(columns)


def _get_all_races(path: str) -> list[dict]:
    """Fetch every page and return all race entries (laps arrive split across pages)."""
    races, offset = [], 0
    while True:
        data = _get(path, offset)
        races.extend(data["RaceTable"]["Races"])
        offset += PAGE_SIZE
        if offset >= int(data["total"]):
            return races


def _get(path: str, offset: int) -> dict:
    """GET one page, spaced for the rate limit, with one retry if throttled (HTTP 429)."""
    global _last_call
    for _ in range(2):
        time.sleep(max(0.0, MIN_INTERVAL_S - (time.monotonic() - _last_call)))
        resp = _http.get(f"{BASE_URL}/{path}.json",
                         params={"limit": PAGE_SIZE, "offset": offset}, timeout=30)
        _last_call = time.monotonic()
        if resp.status_code != 429:
            break
        time.sleep(float(resp.headers.get("Retry-After", 5)))
    resp.raise_for_status()
    logger.info("GET %s offset=%d", path, offset)
    return resp.json()["MRData"]
