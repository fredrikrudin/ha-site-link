"""Remote site: tell the main site which updates are available, and install one.

Off until the remote site turns it on. The remote site can let the main site
only see updates, or also install them, and can ask for a code each time. The
main site can only pick from the updates this site listed. Only the latest
version is installed, never one the main site names.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.components.update import UpdateEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_SUPPORTED_FEATURES, STATE_ON
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers.event import TrackStates, async_track_state_change_filtered
from homeassistant.util import dt as dt_util

from .channel import ChannelError, SecureChannel
from .const import CONF_APPROVER, CONF_UPDATES, CONF_UPDATES_CODE, DOMAIN, NAME
from .mfa import CodeChecker

_LOGGER = logging.getLogger(__name__)

OFF, SHOW, INSTALL = "off", "show", "install"
SUMMARY = 600  # characters of release notes, enough to decide
MERGE = 2  # seconds: many update entities change at once after a check


@callback
def mode(entry: ConfigEntry) -> str:
    """Return off, show or install."""
    chosen = entry.options.get(CONF_UPDATES, OFF)
    return chosen if chosen in (SHOW, INSTALL) else OFF


@callback
def needs_code(entry: ConfigEntry) -> bool:
    """Return if installing needs a code. Only with an approver to check it."""
    return bool(entry.options.get(CONF_UPDATES_CODE, True)) and bool(
        entry.options.get(CONF_APPROVER)
    )


def _describe(state: State) -> dict[str, Any]:
    attrs = state.attributes
    features = attrs.get(ATTR_SUPPORTED_FEATURES) or 0
    summary = attrs.get("release_summary") or ""
    return {
        "key": state.entity_id,
        "title": attrs.get("title") or state.name,
        "installed": attrs.get("installed_version"),
        "latest": attrs.get("latest_version"),
        "url": attrs.get("release_url")
        if str(attrs.get("release_url", "")).startswith("https://")
        else None,
        "summary": summary[:SUMMARY],
        "progress": attrs.get("in_progress") is True,
        "percent": attrs.get("update_percentage"),
        "backup": bool(features & UpdateEntityFeature.BACKUP),
        "install": bool(features & UpdateEntityFeature.INSTALL),
    }


@callback
def available(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Return the updates that can be installed now, or are being installed."""
    items = [
        _describe(state)
        for state in hass.states.async_all("update")
        if state.state == STATE_ON or state.attributes.get("in_progress") is True
    ]
    return sorted(items, key=lambda item: str(item["title"]).lower())


class Updater:
    """Sends the list of updates over one connection, and installs on request."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        channel: SecureChannel,
        checker: CodeChecker,
    ) -> None:
        """Initialize."""
        self._hass = hass
        self._entry = entry
        self._channel = channel
        self._checker = checker
        self._busy = False
        self._changed = asyncio.Event()

    async def run(self) -> None:
        """Send the list now and after every change, while updates are shown."""
        tracker = async_track_state_change_filtered(
            self._hass, TrackStates(False, set(), {"update"}), self._state_changed
        )
        try:
            while True:
                await self._send()
                await self._changed.wait()
                await asyncio.sleep(MERGE)
                self._changed.clear()
        except ChannelError:
            return
        finally:
            tracker.async_remove()

    @callback
    def options_changed(self) -> None:
        """Send again: the main site may now see more, or nothing."""
        self._changed.set()

    @callback
    def _state_changed(self, _event: Event) -> None:
        self._changed.set()

    async def _send(self) -> None:
        shown = mode(self._entry)
        await self._channel.send(
            "updates",
            mode=shown,
            code=needs_code(self._entry),
            items=available(self._hass) if shown != OFF else [],
        )

    @callback
    def handle(self, message: Mapping[str, Any]) -> None:
        """Handle one request at a time. Others are ignored, and time out."""
        if self._busy:
            return
        self._busy = True
        self._hass.async_create_task(self._answer(message))

    async def _answer(self, message: Mapping[str, Any]) -> None:
        try:
            if message["type"] == "check_updates":
                error = await self._check()
            else:
                error = await self._install(message)
            await self._channel.send("result", id=message.get("id"), error=error)
        except ChannelError:
            return
        finally:
            self._busy = False

    async def _check(self) -> str | None:
        if mode(self._entry) == OFF:
            return "updates_off"
        entities = [state.entity_id for state in self._hass.states.async_all("update")]
        if entities:
            # Each integration asks its own source. The list is sent again when
            # something changes.
            await self._hass.services.async_call(
                "homeassistant",
                "update_entity",
                {"entity_id": entities},
                blocking=False,
            )
        return None

    async def _install(self, message: Mapping[str, Any]) -> str | None:
        hass, entry = self._hass, self._entry
        if mode(entry) != INSTALL:
            return "updates_off"
        key = message.get("key")
        item = next((i for i in available(hass) if i["key"] == key), None)
        if item is None or item["progress"] or not item["install"]:
            return "no_update"
        used = ""
        if needs_code(entry):
            user_id = entry.options.get(CONF_APPROVER)
            if error := await self._checker.async_check(user_id, message.get("code")):
                _LOGGER.warning("Update asked for by %s: %s", entry.title, error)
                if error == "wrong_code":
                    self._notify(f"asked to update {item['title']}, with a wrong code.")
                return error
            user = await hass.auth.async_get_user(user_id) if user_id else None
            used = f" A code from {user.name if user else 'the approver'} was used."
        data: dict[str, Any] = {"entity_id": key}
        if item["backup"]:
            data["backup"] = message.get("backup") is True
        self._notify(
            f"started an update of {item['title']}, "
            f"from {item['installed']} to {item['latest']}."
            + (" A backup is made first." if data.get("backup") else "")
            + used
        )
        hass.bus.async_fire(
            f"{DOMAIN}_update",
            {"name": entry.title, "entity_id": key, "version": item["latest"]},
        )
        hass.async_create_task(self._run_install(item["title"], data))
        return None

    async def _run_install(self, title: str, data: dict[str, Any]) -> None:
        try:
            await self._hass.services.async_call(
                "update", "install", data, blocking=True
            )
        except Exception as err:  # noqa: BLE001 - any failure is reported the same way
            _LOGGER.warning("Update of %s failed: %s", title, err)
            self._notify(f"asked to update {title}. It failed: {err}")

    @callback
    def _notify(self, text: str) -> None:
        now = dt_util.now().strftime("%Y-%m-%d %H:%M")
        persistent_notification.async_create(
            self._hass, f"{now}: **{self._entry.title}** {text}", title=NAME
        )
