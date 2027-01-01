"""How long the connection has been up, kept longer than the recorder keeps it.

Seconds are counted per hour and per day: connected, paused and offline, and how
often the connection dropped. Time when Home Assistant was not running is not
counted, so it shows as unknown rather than as offline.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import time
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .state import LinkState, Status

ON, PAUSED, OFF, DROPS = range(4)
HOURS_KEPT = 31 * 24
DAYS_KEPT = 400
SAVE_DELAY = 300
TICK = 60


def _key(entry_id: str) -> str:
    return f"{DOMAIN}.history.{entry_id}"


async def async_remove_history(hass: HomeAssistant, entry_id: str) -> None:
    """Delete what was kept for a removed site."""
    await Store(hass, 1, _key(entry_id), private=True).async_remove()


class StatusLog:
    """Counts the time in each state for one connection."""

    def __init__(self, hass: HomeAssistant, entry_id: str, link: LinkState) -> None:
        """Start empty. Call async_load before start."""
        self._hass = hass
        self._link = link
        self._store: Store[dict[str, Any]] = Store(
            hass, 1, _key(entry_id), private=True
        )
        self.hours: dict[int, list[int]] = {}
        self.days: dict[str, list[int]] = {}
        self._state: int | None = None
        self._since = time.time()
        self._stops: list = []

    async def async_load(self) -> None:
        """Read what was kept."""
        data = await self._store.async_load() or {}
        self.hours = {int(k): v for k, v in data.get("hours", {}).items()}
        self.days = dict(data.get("days", {}))

    @callback
    def start(self) -> None:
        """Follow the connection."""
        self._state = self._classify()
        self._since = time.time()
        self._stops = [
            self._link.add_listener(self._changed),
            async_track_time_interval(self._hass, self._tick, timedelta(seconds=TICK)),
        ]

    @callback
    def stop(self) -> None:
        """Stop following, and save what was counted."""
        for stop in self._stops:
            stop()
        self._stops = []
        self._account()
        self._store.async_delay_save(self._data, 0)

    def _classify(self) -> int | None:
        link = self._link
        if link.online:
            return ON
        if link.status == Status.PAUSED:
            return PAUSED
        if link.online is None:
            return None  # just after a start, nobody knows yet
        return OFF

    @callback
    def _changed(self) -> None:
        new = self._classify()
        if new == self._state:
            return
        self._account()
        if self._state == ON and new is not None:
            self._bucket(time.time())[DROPS] += 1
            self._day(time.time())[DROPS] += 1
        self._state = new
        self._store.async_delay_save(self._data, SAVE_DELAY)

    @callback
    def _tick(self, _now: datetime) -> None:
        self._account()
        self._store.async_delay_save(self._data, SAVE_DELAY)

    def _bucket(self, moment: float) -> list[int]:
        return self.hours.setdefault(int(moment // 3600 * 3600), [0, 0, 0, 0])

    def _day(self, moment: float) -> list[int]:
        day = dt_util.as_local(dt_util.utc_from_timestamp(moment)).date().isoformat()
        return self.days.setdefault(day, [0, 0, 0, 0])

    def _account(self) -> None:
        """Add the time since the last count to the state it was in."""
        now = time.time()
        start, self._since = self._since, now
        if self._state is None or now <= start:
            return
        while start < now:
            # Split at the next hour, so each piece is in one hour and one day.
            end = min(now, (start // 3600 + 1) * 3600)
            seconds = round(end - start)
            self._bucket(start)[self._state] += seconds
            self._day(start)[self._state] += seconds
            start = end
        self._trim(now)

    def _trim(self, now: float) -> None:
        oldest = now - HOURS_KEPT * 3600
        for hour in [h for h in self.hours if h < oldest]:
            del self.hours[hour]
        if len(self.days) > DAYS_KEPT:
            for day in sorted(self.days)[: len(self.days) - DAYS_KEPT]:
                del self.days[day]

    def _data(self) -> dict[str, Any]:
        self._account()
        return {"hours": self.hours, "days": self.days}

    @callback
    def export(self) -> dict[str, Any]:
        """Return everything kept, counted up to now."""
        self._account()
        return {
            "hours": sorted([hour, *v] for hour, v in self.hours.items()),
            "days": sorted([day, *v] for day, v in self.days.items()),
            "now": time.time(),
        }
