"""Find F1 sessions and load their tables, cached as Parquet."""

import difflib
import logging
import re
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from f1_agent import jolpica
from f1_agent.errors import AmbiguousRace, RaceNotFound, SessionNotHeld,UnSupportedSession

logger = logging.getLogger(__name__)

SESSIONS = {"R": "Race", "Q": "Qualifying", "S": "Sprint"}   # practice comes with OpenF1
TABLES = ("results", "laps")


@dataclass(frozen=True)
class RaceInfo:
    year: int
    round: int
    event_name: str      # the race we actually matched, e.g. "Italian Grand Prix"
    session_name: str    # "Race", "Qualifying" or "Sprint"


class DataLoader:
    def __init__(self, cache_root: str | Path = "cache"):
        self.tables_dir = Path(cache_root) / "tables"
        self._schedules: dict[int, list[dict]] = {}

    def find_session(self, year: int, race: str | int, session: str) -> RaceInfo:
        """Resolve a race (name or round) and a session code to one RaceInfo."""
        if session not in SESSIONS:
            raise UnSupportedSession(f"Unknown session {session!r}; expected one of {list(SESSIONS)}")
        races = self._schedule(year)
        if isinstance(race, int):
            matches = [r for r in races if int(r["round"]) == race]
        else:
            matches = _match_race(race, races)
        if not matches:
            raise RaceNotFound(f"No {year} race matches {race!r}")
        if len(matches) > 1:
            names = ", ".join(r["raceName"] for r in matches)
            raise AmbiguousRace(f"{race!r} matches several {year} races: {names}")
        match = matches[0]
        # Assumes the schedule has a "Sprint" field on sprint weekends: check on a known one.
        if session == "S" and "Sprint" not in match:
            raise SessionNotHeld(f"No sprint at the {year} {match['raceName']}")

        info = RaceInfo(year, int(match["round"]), match["raceName"], SESSIONS[session])
        logger.info("Resolved %r / %r -> %s", race, session, info)
        return info

    def load_tables(self, info: RaceInfo) -> dict[str, pd.DataFrame]:
        """Return results and laps; from Parquet if cached, else from the source."""
        folder = self._session_dir(info)
        if folder.exists():
            logger.info("Cache hit: %s", folder)
            return {name: pd.read_parquet(folder / f"{name}.parquet") for name in TABLES}
        logger.info("Cache miss, fetching: %s", info)
        tables = jolpica.fetch_tables(info.year, info.round, info.session_name)
        self._save(folder, info, tables)
        return tables

    def _schedule(self, year: int) -> list[dict]:
        if year not in self._schedules:
            self._schedules[year] = jolpica.fetch_schedule(year)
        return self._schedules[year]

    def _session_dir(self, info: RaceInfo) -> Path:
        return self.tables_dir / str(info.year) / f"{info.round:02d}_{info.session_name}"

    def _save(self, folder: Path, info: RaceInfo, tables: dict[str, pd.DataFrame]) -> None:
        """Write everything to a temp folder, then rename it: all or nothing."""
        tmp = folder.with_name(folder.name + ".tmp")
        if tmp.exists():
            shutil.rmtree(tmp)            # leftover from an earlier crashed write
        tmp.mkdir(parents=True)
        for name, df in tables.items():
            df.to_parquet(tmp / f"{name}.parquet")
        meta = asdict(info) | {"source": "jolpica",
                               "fetched_at": datetime.now(timezone.utc).isoformat()}
        pd.DataFrame([meta]).to_parquet(tmp / "session_info.parquet")
        tmp.rename(folder)


def _normalise(text: str) -> str:
    return re.sub(r"\b(grand prix|gp)\b", "", text.lower()).strip()


def _match_race(query: str, races: list[dict]) -> list[dict]:
    """Match free text against race name, circuit, city and country. May return several."""
    by_name: dict[str, list[dict]] = {}
    for r in races:
        loc = r["Circuit"]["Location"]
        for text in (r["raceName"], r["Circuit"]["circuitName"], loc["locality"], loc["country"]):
            bucket = by_name.setdefault(_normalise(text), [])
            if r not in bucket:
                bucket.append(r)
    hits = difflib.get_close_matches(_normalise(query), list(by_name), n=1, cutoff=0.6)
    return by_name[hits[0]] if hits else []
