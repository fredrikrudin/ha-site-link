"""Base entity."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity, EntityDescription
from homeassistant.util import slugify

from .const import DOMAIN, NAME
from .state import LinkState


def rsm_entity_id(platform: str, site: str, name: str) -> str:
    """Suggest an ID that shows an entity belongs to another site."""
    return f"{platform}.rsm_{slugify(site)}_{slugify(name)}"


def site_device(entry: ConfigEntry) -> DeviceInfo:
    """Return the device that stands for the other site."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer=NAME,
        entry_type=DeviceEntryType.SERVICE,
    )


class LinkEntity(Entity):
    """An entity that follows the connection state."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        platform: str,
        entry: ConfigEntry[LinkState],
        description: EntityDescription,
    ) -> None:
        """Initialize."""
        self.entity_description = description
        self.link = entry.runtime_data
        self.entity_id = rsm_entity_id(platform, entry.title, description.key)
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = site_device(entry)

    async def async_added_to_hass(self) -> None:
        """Follow changes."""
        self.async_on_remove(self.link.add_listener(self.async_write_ha_state))
