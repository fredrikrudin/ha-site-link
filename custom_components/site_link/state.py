"""Connection state shared by both roles and shown by the entities."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from enum import StrEnum

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.util import dt as dt_util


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
    def _notify_online(self) -> None:
        for listener in list(self._online_listeners):
            listener()
        self.notify()

    @callback
    def notify(self) -> None:
        """Tell the entities that something changed."""
        for listener in list(self._listeners):
            listener()

    @callback
    def set_online(self) -> None:
        """Mark as connected."""
        self.online = True
        self.status = Status.CONNECTED
        self.next_attempt = None
        self.connected_since = self.last_contact = dt_util.utcnow()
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
        self.online = False
        self.connected_since = None
        self.latency = None
        self._notify_online()

    @callback
    def end_grace(self, _now: datetime) -> None:
        """Stop showing "unknown" if nothing has connected since the start."""
        if self.online is None:
            self.set_offline()
