"""Reconnect now."""

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import LinkEntity
from .state import LinkState


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[LinkState],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the button."""
    description = ButtonEntityDescription(
        key="reconnect",
        translation_key="reconnect",
        entity_category=EntityCategory.CONFIG,
    )
    async_add_entities([ReconnectButton("button", entry, description)])


class ReconnectButton(LinkEntity, ButtonEntity):
    """Makes a new connection."""

    async def async_press(self) -> None:
        """Reconnect."""
        await self.link.async_reconnect()
