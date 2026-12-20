"""Switches and plugs the remote site lets this site control."""

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .hub import Site
from .mirror import MirrorEntity
from .state import LinkState


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[LinkState],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add switches when they are shared."""
    if isinstance(site := entry.runtime_data, Site):
        site.mirror.register_platform("switch", MirrorSwitch, async_add_entities)


class MirrorSwitch(MirrorEntity, SwitchEntity):
    """A switch at the remote site."""

    @property
    def device_class(self) -> SwitchDeviceClass | None:
        """Return the device class."""
        return self.device_class_from(SwitchDeviceClass)
