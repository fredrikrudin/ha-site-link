"""Remote site: change what is shared, from here or from the main site.

From the main site, adding needs a code that is checked here. Removing does not,
because it only takes access away.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable, Mapping
import logging
import time
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.util import dt as dt_util

from .channel import ChannelError, SecureChannel
from .const import (
    CATALOG_CHUNK,
    CONF_APPROVER,
    CONF_CONTROL,
    CONF_SHARE,
    DOMAIN,
    LOCAL_DOMAINS,
    MANAGE_WINDOW,
    MAX_CATALOG,
    MAX_SHARED,
    NAME,
    SHARE_DOMAINS,
)
from .mfa import CodeChecker, async_can_approve
from .share import clean_options

_LOGGER = logging.getLogger(__name__)


class ManageError(Exception):
    """A change was refused. The text is a translation key."""


async def async_can_manage(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Return if the main site may ask for changes."""
    user_id = entry.options.get(CONF_APPROVER)
    return bool(user_id) and await async_can_approve(
        hass, await hass.auth.async_get_user(user_id)
    )


@callback
def catalog(
    hass: HomeAssistant, entry: ConfigEntry, *, local: bool
) -> list[dict[str, str]]:
    """List everything that can be shared, with names but without states.

    Cameras can only be added here, so the main site is not told about others.
    """
    entities, devices = er.async_get(hass), dr.async_get(hass)
    areas = ar.async_get(hass)
    share = entry.options.get(CONF_SHARE, [])
    control = entry.options.get(CONF_CONTROL, [])
    items = []
    for state in hass.states.async_all(SHARE_DOMAINS):
        registered = entities.async_get(state.entity_id)
        chosen = state.entity_id in share
        if state.domain in LOCAL_DOMAINS and not (local or chosen):
            continue
        area_id = None
        if registered:
            if registered.platform == DOMAIN or (registered.hidden_by and not chosen):
                continue
            area_id = registered.area_id
            if not area_id and registered.device_id:
                device = devices.async_get(registered.device_id)
                area_id = device.area_id if device else None
        area = areas.async_get_area(area_id) if area_id else None
        items.append(
            {
                "id": state.entity_id,
                "name": state.name[:80],
                "area": area.name[:40] if area else "",
                "level": "control"
                if state.entity_id in control
                else "show"
                if chosen
                else "",
            }
        )
    items.sort(key=lambda item: (not item["level"], item["name"].casefold()))
    return items[:MAX_CATALOG]


@callback
def change_sharing(
    hass: HomeAssistant,
    entry: ConfigEntry,
    share: Iterable[str],
    control: Iterable[str],
    *,
    local: bool,
) -> list[str]:
    """Save a new choice, and return a line for every difference."""
    share, control = set(share), set(control)
    old_share = entry.options.get(CONF_SHARE, [])
    old_control = entry.options.get(CONF_CONTROL, [])
    known = {item["id"] for item in catalog(hass, entry, local=local)} | set(old_share)
    if not (share | control) <= known:
        raise ManageError("not_allowed")
    if len(share | control) > MAX_SHARED:
        raise ManageError("too_many")
    # Keeps the order, so that nothing moves around.
    order = [*old_share, *sorted((share | control) - set(old_share))]
    options = clean_options(
        hass,
        [e for e in order if e in share | control],
        [e for e in order if e in control],
    )

    def name(entity_id: str) -> str:
        state = hass.states.get(entity_id)
        return f"{state.name} ({entity_id})" if state else entity_id

    changes = []
    for entity_id in dict.fromkeys([*old_share, *options[CONF_SHARE]]):
        before = (entity_id in old_share, entity_id in old_control)
        after = (entity_id in options[CONF_SHARE], entity_id in options[CONF_CONTROL])
        if before != after:
            level = (
                "can be controlled" if after[1] else "shown" if after[0] else "removed"
            )
            changes.append(f"{name(entity_id)}: {level}")
    if changes:
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, **options}
        )
    return changes


class Manager:
    """Handles requests for changes that arrive over one connection."""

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
        self._open_until = 0.0
        self._task: asyncio.Task[None] | None = None

    @callback
    def handle(self, message: Mapping[str, Any]) -> None:
        """Handle one request at a time. Others are ignored, and time out."""
        if self._task and not self._task.done():
            return
        self._task = self._hass.async_create_task(self._answer(message))

    async def _answer(self, message: Mapping[str, Any]) -> None:
        request_id, error = message.get("id"), None
        try:
            try:
                if not await async_can_manage(self._hass, self._entry):
                    raise ManageError("manage_off")
                match message["type"]:
                    case "manage_open":
                        await self._open(message)
                    case "manage_save":
                        self._save(message)
                    case "manage_remove":
                        self._remove(message)
            except ManageError as err:
                error = str(err)
            await self._channel.send("result", id=request_id, error=error)
        except ChannelError:
            pass

    async def _open(self, message: Mapping[str, Any]) -> None:
        self._open_until = 0.0
        user_id = self._entry.options[CONF_APPROVER]
        if error := await self._checker.async_check(user_id, message.get("code")):
            _LOGGER.warning("Change asked for by %s: %s", self._entry.title, error)
            if error == "wrong_code":
                self._notify("asked to change what is shared, with a wrong code.")
            raise ManageError(error)
        self._open_until = time.monotonic() + MANAGE_WINDOW
        items = catalog(self._hass, self._entry, local=False)
        for start in range(0, len(items), CATALOG_CHUNK):
            await self._channel.send(
                "catalog",
                id=message.get("id"),
                items=items[start : start + CATALOG_CHUNK],
            )

    @callback
    def _save(self, message: Mapping[str, Any]) -> None:
        if time.monotonic() > self._open_until:
            raise ManageError("expired")
        self._change(_ids(message, CONF_SHARE), _ids(message, CONF_CONTROL))
        self._open_until = 0.0  # one code, one change

    @callback
    def _remove(self, message: Mapping[str, Any]) -> None:
        gone = _ids(message, "entities")
        options = self._entry.options
        self._change(
            set(options.get(CONF_SHARE, [])) - gone,
            set(options.get(CONF_CONTROL, [])) - gone,
        )

    @callback
    def _change(self, share: set[str], control: set[str]) -> None:
        changes = change_sharing(self._hass, self._entry, share, control, local=False)
        if not changes:
            return
        self._notify("changed what is shared:\n\n- " + "\n- ".join(changes))
        self._hass.bus.async_fire(
            f"{DOMAIN}_sharing_changed", {"name": self._entry.title, "changes": changes}
        )

    @callback
    def _notify(self, text: str) -> None:
        now = dt_util.now().strftime("%Y-%m-%d %H:%M")
        persistent_notification.async_create(
            self._hass, f"{now}: **{self._entry.title}** {text}", title=NAME
        )


def _ids(message: Mapping[str, Any], key: str) -> set[str]:
    value = message.get(key)
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ManageError("not_allowed")
    return set(value)
