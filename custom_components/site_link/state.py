"""Connection state shared by both roles and shown by the entities."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.util import dt as dt_util

from .const import SEEN_SAVE


class Status(StrEnum):
    """What the connection is doing."""

    CONNECTED = "connected"
    CONNECTING = "connecting"
    WAITING = "waiting"  # remote site: until the next attempt
    OFFLINE = "offline"  # main site: can only wait for the remote site
    PAUSED = "paused"
    REVOKED = "revoked"


class LinkState:
    """What is known about the connection to the other site."""

    def __init__(self) -> None:
        """Start as unknown, until connected or the startup grace has passed."""
        self.online: bool | None = None
        self.status = Status.CONNECTING
        self.next_attempt: datetime | None = None
        self.connected_since: datetime | None = None
        self.last_contact: datetime | None = None
        self.disconnects = 0
        self.source: str | None = None
        self.latency: int | None = None
        self._listeners: set[CALLBACK_TYPE] = set()
        self._online_listeners: set[CALLBACK_TYPE] = set()
        self._live_listeners: set[CALLBACK_TYPE] = set()
        self.closed = False
        self.save_seen: Callable[[datetime], None] = lambda _seen: None
        self._seen_saved: datetime | None = None
        self.history: Any = None  # the StatusLog, set up with the entry

    @callback
    def add_listener(self, listener: CALLBACK_TYPE) -> Callable[[], None]:
        """Call listener on every change. Returns a function that stops it."""
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    @callback
    def add_online_listener(self, listener: CALLBACK_TYPE) -> Callable[[], None]:
        """Call listener only when the connection comes or goes."""
        self._online_listeners.add(listener)
        return lambda: self._online_listeners.discard(listener)

    @callback
    def add_live_listener(self, listener: CALLBACK_TYPE) -> Callable[[], None]:
        """Call listener on every sign of life, which can be often."""
        self._live_listeners.add(listener)
        return lambda: self._live_listeners.discard(listener)

    @callback
    def touch(self) -> None:
        """Remember that the other site was heard from just now."""
        self.last_contact = now = dt_util.utcnow()
        if not self._seen_saved or now - self._seen_saved > timedelta(
            seconds=SEEN_SAVE
        ):
            self._save_seen()
        for listener in list(self._live_listeners):
            listener()

    @callback
    def _save_seen(self) -> None:
        if self.last_contact:
            self._seen_saved = self.last_contact
            self.save_seen(self.last_contact)

    @callback
    def close(self) -> None:
        """Tell everyone who follows this that it is no longer used."""
        self.closed = True
        for listener in list(self._live_listeners):
            listener()

    @callback
    def _notify_online(self) -> None:
        for listener in list(self._online_listeners):
            listener()
        self.notify()

    @callback
    def notify(self) -> None:
        """Tell the entities that something changed."""
        for listener in [*self._listeners, *self._live_listeners]:
            listener()

    @callback
    def set_online(self) -> None:
        """Mark as connected."""
        self.online = True
        self.status = Status.CONNECTED
        self.next_attempt = None
        self.connected_since = dt_util.utcnow()
        self.touch()
        self._notify_online()

    @callback
    def set_status(self, status: Status, next_attempt: datetime | None = None) -> None:
        """Show what happens while there is no connection."""
        self.status = status
        self.next_attempt = next_attempt
        self.notify()

    @callback
    def options_changed(self) -> None:
        """Apply changed options."""
        self.notify()

    async def async_reconnect(self) -> None:
        """Drop the connection, if there is one, and make a new one."""
        raise NotImplementedError

    @callback
    def set_offline(self) -> None:
        """Mark as disconnected."""
        if self.online:
            self.disconnects += 1
            self._save_seen()
        self.online = False
        self.connected_since = None
        self.latency = None
        self._notify_online()

    @callback
    def end_grace(self, _now: datetime) -> None:
        """Stop showing "unknown" if nothing has connected since the start."""
        if self.online is None:
            self.set_offline()
