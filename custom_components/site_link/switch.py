"""Switches and plugs the remote site lets this site control, and saving data."""

from typing import Any

from homeassistant.components.switch import (
    SwitchDeviceClass,
    SwitchEntity,
    SwitchEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_SAVE_DATA
from .entity import LinkEntity
from .hub import Site
from .mirror import MirrorEntity
from .state import LinkState


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[LinkState],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add switches when they are shared, or the setting of a remote site."""
    if isinstance(site := entry.runtime_data, Site):
        site.mirror.register_platform("switch", MirrorSwitch, async_add_entities)
    else:
        async_add_entities([SaveDataSwitch(hass, entry)])


class MirrorSwitch(MirrorEntity, SwitchEntity):
    """A switch at the remote site."""

    @property
    def device_class(self) -> SwitchDeviceClass | None:
        """Return the device class."""
        return self.device_class_from(SwitchDeviceClass)


class SaveDataSwitch(LinkEntity, SwitchEntity):
    """Send smaller and fewer pictures, for example on mobile data."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry[LinkState]) -> None:
        """Initialize."""
        super().__init__(
            "switch",
            entry,
            SwitchEntityDescription(
                key=CONF_SAVE_DATA,
                translation_key=CONF_SAVE_DATA,
                icon="mdi:signal-4g",
                entity_category=EntityCategory.CONFIG,
            ),
        )
        self._entry = entry

    @property
    def is_on(self) -> bool:
        """Return the setting."""
        return self._entry.options.get(CONF_SAVE_DATA, False)

    def _set(self, value: bool) -> None:
        self.hass.config_entries.async_update_entry(
            self._entry, options={**self._entry.options, CONF_SAVE_DATA: value}
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Save data."""
        self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Send normal pictures."""
        self._set(False)
