"""Remote site: restart Home Assistant, or the computer, when the main site asks.

Off until the remote site turns it on. If the remote site has chosen whose
authenticator app approves changes, every restart needs a new code from it,
checked here. The answer is sent before the restart, and the configuration is
checked first, so that a restart never leaves the site without Home Assistant.
"""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.config import async_check_ha_config_file
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.hassio import is_hassio
from homeassistant.util import dt as dt_util

from .channel import ChannelError, SecureChannel
from .const import CONF_APPROVER, CONF_RESTART, DOMAIN, NAME
from .mfa import CodeChecker

_LOGGER = logging.getLogger(__name__)

OFF, CORE, HOST = "off", "core", "host"
DELAY = 2  # seconds, so that the answer reaches the main site first


@callback
def allowed(hass: HomeAssistant, entry: ConfigEntry) -> str:
    """Return what the main site may restart: off, core or host."""
    chosen = entry.options.get(CONF_RESTART, OFF)
    if chosen == HOST and not is_hassio(hass):
        return CORE  # without the Supervisor there is no computer to restart
    return chosen if chosen in (CORE, HOST) else OFF


@callback
def needs_code(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Return if a restart needs a code. It does when an approver is chosen."""
    return bool(entry.options.get(CONF_APPROVER))


class Restarter:
    """Handles requests to restart that arrive over one connection."""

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

    @callback
    def handle(self, message: Mapping[str, Any]) -> None:
        """Handle one request at a time. Others are ignored, and time out."""
        if self._busy:
            return
        self._busy = True
        self._hass.async_create_task(self._answer(message))

    async def _answer(self, message: Mapping[str, Any]) -> None:
        try:
            error = await self._check(message)
            await self._channel.send("result", id=message.get("id"), error=error)
        except ChannelError:
            return
        finally:
            self._busy = False
        if error is None:
            target = HOST if message.get("target") == HOST else CORE
            async_call_later(
                self._hass, DELAY, callback(lambda _now: self._restart(target))
            )

    async def _check(self, message: Mapping[str, Any]) -> str | None:
        hass, entry = self._hass, self._entry
        can = allowed(hass, entry)
        target = message.get("target")
        if can == OFF or target not in (CORE, HOST):
            return "restart_off"
        if target == HOST and can != HOST:
            return "restart_off"
        used = ""
        if needs_code(hass, entry):
            user_id = entry.options.get(CONF_APPROVER)
            if error := await self._checker.async_check(user_id, message.get("code")):
                _LOGGER.warning("Restart asked for by %s: %s", entry.title, error)
                if error == "wrong_code":
                    self._notify("asked for a restart, with a wrong code.")
                return error
            user = await hass.auth.async_get_user(user_id) if user_id else None
            used = f" A code from {user.name if user else 'the approver'} was used."
        if target == CORE and (problem := await async_check_ha_config_file(hass)):
            _LOGGER.warning(
                "Restart refused, the configuration has errors: %s", problem
            )
            self._notify(
                "asked for a restart. It was refused, because the configuration "
                "has errors."
            )
            return "config_invalid"
        what = "the computer" if target == HOST else "Home Assistant"
        self._notify(f"restarted {what}.{used}")
        hass.bus.async_fire(
            f"{DOMAIN}_restart", {"name": entry.title, "target": target}
        )
        return None

    @callback
    def _restart(self, target: str) -> None:
        if target == HOST:
            self._hass.async_create_task(
                self._hass.services.async_call("hassio", "host_reboot")
            )
        else:
            self._hass.async_create_task(
                self._hass.services.async_call("homeassistant", "restart")
            )

    @callback
    def _notify(self, text: str) -> None:
        now = dt_util.now().strftime("%Y-%m-%d %H:%M")
        persistent_notification.async_create(
            self._hass, f"{now}: **{self._entry.title}** {text}", title=NAME
        )
