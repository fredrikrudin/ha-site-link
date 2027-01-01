"""Remote site: what is shared, and which commands are carried out.

This site decides. Nothing the main site sends can widen these rules.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable, Mapping
import logging
import time
from typing import Any

import voluptuous as vol

from homeassistant.components.logbook import async_log_entry
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import (
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event

from .channel import ChannelError, SecureChannel
from .const import (
    COMMAND_MAX_AGE,
    COMMAND_TIMEOUT,
    CONF_CONTROL,
    CONF_SAVE_DATA,
    CONF_SHARE,
    CONTROL_DOMAINS,
    DOMAIN,
    MAX_COMMANDS,
    MAX_SHARED,
    SHARE_DOMAINS,
    SNAPSHOT_CHUNK,
)
from .restart import allowed, needs_code

_LOGGER = logging.getLogger(__name__)

# The only attributes that ever leave this site.
_ATTRIBUTES = {
    "sensor": ("device_class", "state_class", "unit_of_measurement", "icon"),
    "binary_sensor": ("device_class", "icon"),
    # Never entity_picture or access_token, which give access to the camera itself.
    "camera": ("icon",),
    "switch": ("device_class", "icon"),
    "light": (
        "icon",
        "brightness",
        "color_mode",
        "color_temp_kelvin",
        "hs_color",
        "max_color_temp_kelvin",
        "min_color_temp_kelvin",
        "supported_color_modes",
    ),
}
_SERVICES = {
    "light": {
        "turn_on": vol.Schema(
            {
                vol.Optional("brightness"): vol.All(int, vol.Range(1, 255)),
                vol.Optional("color_temp_kelvin"): vol.All(int, vol.Range(1000, 20000)),
                vol.Optional("hs_color"): vol.ExactSequence(
                    [
                        vol.All(vol.Any(int, float), vol.Range(0, 360)),
                        vol.All(vol.Any(int, float), vol.Range(0, 100)),
                    ]
                ),
            }
        ),
        "turn_off": vol.Schema({}),
    },
    "switch": {"turn_on": vol.Schema({}), "turn_off": vol.Schema({})},
}


def _domain(entity_id: str) -> str:
    return entity_id.partition(".")[0]


def clean_options(
    hass: HomeAssistant, share: Iterable[str], control: Iterable[str]
) -> dict[str, list[str]]:
    """Keep only what may be shared. What can be controlled is also shared."""
    registry = er.async_get(hass)

    def own(entity_id: str) -> bool:
        # Never pass on entities that came from another site.
        entry = registry.async_get(entity_id)
        return entry is not None and entry.platform == DOMAIN

    allowed = [e for e in dict.fromkeys(control) if _domain(e) in CONTROL_DOMAINS]
    shared = [
        e for e in dict.fromkeys([*share, *allowed]) if _domain(e) in SHARE_DOMAINS
    ]
    shared = [e for e in shared if not own(e)][:MAX_SHARED]
    return {CONF_SHARE: shared, CONF_CONTROL: [e for e in allowed if e in shared]}


class Sharer:
    """Sends shared entities over one connection, and handles its commands."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, channel: SecureChannel):
        """Initialize."""
        self._hass = hass
        self._entry = entry
        self._channel = channel
        self._restart = False
        self._load_options()
        self._changed: set[str] = set()
        self._wake = asyncio.Event()
        self._commands: set[asyncio.Task[None]] = set()
        self._clock_offset = 0.0

    def set_clock(self, main_time: Any) -> None:
        """Learn how the main site's clock differs, to judge a command's age."""
        if isinstance(main_time, int | float):
            self._clock_offset = main_time - time.time()

    def _load_options(self) -> None:
        options = clean_options(
            self._hass,
            self._entry.options.get(CONF_SHARE, ()),
            self._entry.options.get(CONF_CONTROL, ()),
        )
        self._shared = options[CONF_SHARE]
        self._control = frozenset(options[CONF_CONTROL])

    @callback
    def is_shared(self, entity_id: str) -> bool:
        """Return if an entity is shared at this moment."""
        return entity_id in self._shared

    @callback
    def update(self) -> None:
        """Apply new choices at once, without a new connection."""
        self._load_options()
        self._restart = True
        self._wake.set()

    async def run(self, can_manage: Callable[[], Awaitable[bool]]) -> None:
        """Keep the main site up to date."""
        try:
            while True:
                self._restart = False
                await self._channel.send(
                    "features",
                    manage=await can_manage(),
                    test=True,
                    saving=self._entry.options.get(CONF_SAVE_DATA, False),
                    restart=allowed(self._hass, self._entry),
                    restart_code=needs_code(self._hass, self._entry),
                )
                await self._share()
        except ChannelError as err:
            _LOGGER.debug("Stopped sharing: %s", err)

    async def _share(self) -> None:
        """Send everything once, then every change, until the choices change."""
        shared = self._shared
        self._changed.clear()
        unsubscribe = async_track_state_change_event(
            self._hass, shared, self._state_changed
        )
        try:
            items = [self._describe(entity_id) for entity_id in shared]
            for start in range(0, max(len(items), 1), SNAPSHOT_CHUNK):
                await self._channel.send(
                    "snapshot",
                    items=items[start : start + SNAPSHOT_CHUNK],
                    last=start + SNAPSHOT_CHUNK >= len(items),
                )
            while not self._restart:
                await self._wake.wait()
                self._wake.clear()
                changed, self._changed = self._changed, set()
                for entity_id in changed:
                    if entity_id in self._shared:
                        await self._channel.send(
                            "state", item=self._describe(entity_id)
                        )
                await asyncio.sleep(0.2)  # merges bursts of changes
        finally:
            unsubscribe()

    @callback
    def stop(self) -> None:
        """Stop commands that are still running."""
        for task in self._commands:
            task.cancel()

    @callback
    def _state_changed(self, event: Event[EventStateChangedData]) -> None:
        self._changed.add(event.data["entity_id"])
        self._wake.set()

    def _describe(self, entity_id: str) -> dict[str, Any]:
        state = self._hass.states.get(entity_id) or State(entity_id, "unavailable")
        return {
            "id": entity_id,
            "name": state.name[:100],
            "state": state.state,
            "control": entity_id in self._control,
            "attributes": {
                key: state.attributes[key]
                for key in _ATTRIBUTES[state.domain]
                if state.attributes.get(key) is not None
            },
        }

    @callback
    def handle_command(self, message: Mapping[str, Any]) -> None:
        """Carry out a command without holding up the connection."""
        if len(self._commands) >= MAX_COMMANDS:
            return
        task = self._hass.async_create_task(self._execute(message))
        self._commands.add(task)
        task.add_done_callback(self._commands.discard)

    async def _execute(self, message: Mapping[str, Any]) -> None:
        error = await self._try_command(message)
        if error:
            _LOGGER.warning("Refused or failed command from the main site: %s", error)
        try:
            await self._channel.send("result", id=message.get("id"), error=error)
        except ChannelError:
            pass

    async def _try_command(self, message: Mapping[str, Any]) -> str | None:
        """Return why a command was not carried out, or None."""
        entity_id, service = message.get("entity"), message.get("service")
        sent = message.get("time")
        if not isinstance(entity_id, str) or entity_id not in self._control:
            return "not_allowed"
        # A command that was stuck on the way must not act later.
        # Written so that NaN, which is never smaller, is refused too.
        if not isinstance(sent, int | float) or not (
            abs(time.time() + self._clock_offset - sent) <= COMMAND_MAX_AGE
        ):
            return "too_old"
        domain = _domain(entity_id)
        if not isinstance(service, str) or service not in _SERVICES[domain]:
            return "not_allowed"
        try:
            data = _SERVICES[domain][service](message.get("data") or {})
        except vol.Invalid:
            return "not_allowed"
        state = self._hass.states.get(entity_id)
        if state is None or state.state == "unavailable":
            return "unavailable"
        try:
            async with asyncio.timeout(COMMAND_TIMEOUT - 2):
                await self._hass.services.async_call(
                    domain, service, {"entity_id": entity_id, **data}, blocking=True
                )
        except (HomeAssistantError, vol.Invalid, TimeoutError):
            return "failed"
        async_log_entry(
            self._hass,
            state.name,
            f"{service.replace('_', ' ')} by {self._entry.title}",
            DOMAIN,
            entity_id,
        )
        return None
