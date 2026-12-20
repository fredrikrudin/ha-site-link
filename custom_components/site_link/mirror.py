"""Main site: entities that mirror what a remote site shares.

The remote site is authenticated, but what it sends is still checked here.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN, Platform
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback, valid_entity_id
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONTROL_DOMAINS, MAX_SHARED, SHARE_DOMAINS
from .entity import rsm_entity_id, site_device

_LOGGER = logging.getLogger(__name__)
_ICONS = {"light": "mdi:lightbulb", "switch": "mdi:toggle-switch-variant"}


@dataclass(frozen=True, slots=True)
class RemoteEntity:
    """One shared entity as last reported."""

    id: str
    name: str
    state: str
    control: bool
    attributes: Mapping[str, Any]

    @property
    def domain(self) -> str:
        """Domain on the remote site."""
        return self.id.partition(".")[0]

    @property
    def platform(self) -> str:
        """Domain here. What may only be read becomes a binary sensor."""
        if self.domain in CONTROL_DOMAINS and not self.control:
            return Platform.BINARY_SENSOR
        return self.domain

    @classmethod
    def parse(cls, item: Any) -> RemoteEntity | None:
        """Check one item from the remote site."""
        if not isinstance(item, dict):
            return None
        match item:
            case {"id": str(id_), "name": str(name), "state": str(state)}:
                attributes = item.get("attributes")
                if valid_entity_id(id_) and id_.partition(".")[0] in SHARE_DOMAINS:
                    return cls(
                        id_,
                        name[:100],
                        state[:255],
                        item.get("control") is True,
                        attributes if isinstance(attributes, dict) else {},
                    )
        return None


class Mirror:
    """All shared entities of one remote site."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize."""
        self._hass = hass
        self._entry = entry
        self.entities: dict[str, RemoteEntity] = {}
        self._incoming: dict[str, RemoteEntity] = {}
        self._factories: dict[str, Callable[[list[str]], None]] = {}
        self._added: set[tuple[str, str]] = set()
        self._listeners: dict[str, set[CALLBACK_TYPE]] = {}

    @callback
    def register_platform(
        self,
        platform: str,
        factory: type[MirrorEntity],
        async_add_entities: AddConfigEntryEntitiesCallback,
    ) -> None:
        """Let a platform create its entities when they are first shared."""

        @callback
        def add(ids: list[str]) -> None:
            async_add_entities(factory(self._entry, platform, id_) for id_ in ids)

        self._factories[platform] = add

    @callback
    def listen(self, id_: str, listener: CALLBACK_TYPE) -> CALLBACK_TYPE:
        """Call listener when one entity changes."""
        listeners = self._listeners.setdefault(id_, set())
        listeners.add(listener)
        return lambda: listeners.discard(listener)

    @property
    def complete(self) -> bool:
        """Return if the last list has arrived completely."""
        return not self._incoming

    @callback
    def start(self) -> None:
        """Forget a list that was cut off when the last connection ended."""
        self._incoming = {}

    @callback
    def handle_state(self, item: Any) -> None:
        """Update one entity. New ones only arrive in a snapshot."""
        entity = RemoteEntity.parse(item)
        if not entity or not (known := self.entities.get(entity.id)):
            return
        if entity.platform != known.platform:
            return
        self.entities[entity.id] = entity
        self.notify(entity.id)

    @callback
    def handle_snapshot(self, message: Mapping[str, Any]) -> None:
        """Take over the complete list of shared entities."""
        items = message.get("items")
        for item in items if isinstance(items, list) else []:
            entity = RemoteEntity.parse(item)
            if entity and len(self._incoming) < MAX_SHARED:
                self._incoming[entity.id] = entity
        if message.get("last") is not True:
            return
        self.entities, self._incoming = self._incoming, {}
        wanted = {(e.platform, e.id) for e in self.entities.values()}

        # No longer shared, or turned from controllable to read-only or back.
        registry = er.async_get(self._hass)
        prefix = mirror_unique_id(self._entry, "")
        for entry in er.async_entries_for_config_entry(registry, self._entry.entry_id):
            if not entry.unique_id.startswith(prefix):
                continue
            key = (entry.domain, entry.unique_id.removeprefix(prefix))
            if key not in wanted:
                registry.async_remove(entry.entity_id)
        self._added &= wanted

        for platform, add in self._factories.items():
            new = [i for p, i in wanted - self._added if p == platform]
            if new:
                add(sorted(new))
        self._added |= wanted
        for id_ in self.entities:
            self.notify(id_)

    @callback
    def notify(self, id_: str) -> None:
        """Update one entity."""
        for listener in list(self._listeners.get(id_, ())):
            listener()


def mirror_unique_id(entry: ConfigEntry, id_: str) -> str:
    """Return the unique ID of a mirrored entity."""
    return f"{entry.entry_id}_remote_{id_}"


class MirrorEntity(Entity):
    """Base for an entity that lives on a remote site."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, platform: str, id_: str) -> None:
        """Initialize."""
        self.site = entry.runtime_data
        self.remote_id = id_
        self._last = self.site.mirror.entities[id_]
        self.entity_id = rsm_entity_id(platform, entry.title, id_.partition(".")[2])
        self._attr_unique_id = mirror_unique_id(entry, id_)
        self._attr_device_info = site_device(entry)
        self._attr_name = self._last.name

    @property
    def remote(self) -> RemoteEntity:
        """Return what the remote site last reported."""
        self._last = self.site.mirror.entities.get(self.remote_id, self._last)
        return self._last

    @property
    def remote_state(self) -> str | None:
        """Return the state, or None if it is unknown."""
        state = self.remote.state
        return None if state in (STATE_UNKNOWN, STATE_UNAVAILABLE) else state

    @property
    def available(self) -> bool:
        """Never show an old value as if it were current."""
        return self.site.online is True and self.remote.state != STATE_UNAVAILABLE

    @property
    def icon(self) -> str | None:
        """Return the icon."""
        icon = self.remote.attributes.get("icon")
        if isinstance(icon, str) and icon.startswith("mdi:"):
            return icon
        if self.platform.domain != self.remote.domain:
            return _ICONS.get(self.remote.domain)
        return None

    @property
    def is_on(self) -> bool | None:
        """Return the state for everything that is on or off."""
        return None if (state := self.remote_state) is None else state == STATE_ON

    async def async_added_to_hass(self) -> None:
        """Follow the entity and the connection."""
        self.async_on_remove(
            self.site.mirror.listen(self.remote_id, self.async_write_ha_state)
        )
        self.async_on_remove(self.site.add_online_listener(self.async_write_ha_state))

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on."""
        await self.site.async_command(self.remote_id, "turn_on", kwargs)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off."""
        await self.site.async_command(self.remote_id, "turn_off", {})

    def device_class_from[T](self, options: type[T]) -> T | None:
        """Return the device class, if this Home Assistant knows it."""
        try:
            return options(self.remote.attributes.get("device_class"))
        except ValueError:
            return None
