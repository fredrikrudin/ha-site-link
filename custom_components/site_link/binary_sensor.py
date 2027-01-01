"""Whether the other site is connected."""

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_CONFIG_ENTRY_ID, CONF_ICON, MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    CONF_CONTROL,
    CONF_ROLE,
    CONF_SAVE_DATA_ENTITY,
    CONF_SAVE_DATA_STATE,
    CONF_SHARE,
    DEFAULT_ICON,
)
from .entity import LinkEntity
from .hub import Site
from .mirror import MirrorEntity
from .state import LinkState


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[LinkState],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the entity, and those that are shared."""
    if isinstance(site := entry.runtime_data, Site):
        site.mirror.register_platform(
            "binary_sensor", MirrorBinarySensor, async_add_entities
        )
    async_add_entities(
        [
            OnlineSensor(
                "binary_sensor",
                entry,
                BinarySensorEntityDescription(
                    key="online",
                    translation_key="online",
                    device_class=BinarySensorDeviceClass.CONNECTIVITY,
                ),
            )
        ]
    )


class OnlineSensor(LinkEntity, BinarySensorEntity):
    """On while connected, unknown just after a start."""

    _unrecorded_attributes = frozenset({MATCH_ALL})

    def __init__(
        self,
        platform: str,
        entry: ConfigEntry[LinkState],
        description: BinarySensorEntityDescription,
    ) -> None:
        """Add what the cards and the status page need to know."""
        super().__init__(platform, entry, description)
        role = entry.data[CONF_ROLE]
        self._info = {CONF_ROLE: role, ATTR_CONFIG_ENTRY_ID: entry.entry_id}
        self._entry = entry

    @property
    def icon(self) -> str | None:
        """Return the icon of the site, which the cards use too."""
        if isinstance(self.link, Site):
            return self._entry.options.get(CONF_ICON, DEFAULT_ICON)
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return what the cards and the status page need to know."""
        if isinstance(self.link, Site):
            extra: dict[str, Any] = {
                "manage": self.link.can_manage,
                "saving": self.link.saving,
                "restart": self.link.can_restart,
                "restart_code": self.link.restart_code,
                "restarting": self.link.restarting,
                "updates": self.link.updates_mode,
                "updates_code": self.link.updates_code,
                "update_count": sum(not item["progress"] for item in self.link.updates),
                "updates_list": self.link.updates,
            }
        else:
            options = self._entry.options
            extra = {key: options.get(key, []) for key in (CONF_SHARE, CONF_CONTROL)}
            if rule := options.get(CONF_SAVE_DATA_ENTITY):
                extra["save_data_auto"] = [rule, options.get(CONF_SAVE_DATA_STATE)]
        return {
            **self._info,
            **extra,
            "status": self.link.status,
            "next_attempt": self.link.next_attempt,
        }

    @property
    def is_on(self) -> bool | None:
        """Return the state."""
        return self.link.online


class MirrorBinarySensor(MirrorEntity, BinarySensorEntity):
    """A binary sensor, or a light or switch that may only be read."""

    @property
    def device_class(self) -> BinarySensorDeviceClass | None:
        """Return the device class."""
        if self.remote.domain != "binary_sensor":
            return None
        return self.device_class_from(BinarySensorDeviceClass)
