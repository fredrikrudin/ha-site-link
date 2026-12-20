"""Diagnostics about the connection."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from math import isfinite

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from .const import CONF_ROLE, ROLE_MAIN, ROLE_REMOTE
from .entity import LinkEntity
from .hub import Site
from .mirror import MirrorEntity
from .state import LinkState, Status


@dataclass(frozen=True, kw_only=True)
class LinkSensorDescription(SensorEntityDescription):
    """Describes a sensor."""

    value: Callable[[LinkState], StateType | datetime]
    roles: tuple[str, ...] = (ROLE_MAIN, ROLE_REMOTE)


SENSORS = (
    LinkSensorDescription(
        key="status",
        translation_key="status",
        device_class=SensorDeviceClass.ENUM,
        options=list(Status),
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda link: link.status,
    ),
    LinkSensorDescription(
        key="next_attempt",
        translation_key="next_attempt",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda link: link.next_attempt,
    ),
    LinkSensorDescription(
        key="connected_since",
        translation_key="connected_since",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda link: link.connected_since,
    ),
    LinkSensorDescription(
        key="last_contact",
        translation_key="last_contact",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda link: link.last_contact,
    ),
    LinkSensorDescription(
        key="disconnects",
        translation_key="disconnects",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda link: link.disconnects,
    ),
    LinkSensorDescription(
        key="source",
        translation_key="source",
        entity_category=EntityCategory.DIAGNOSTIC,
        roles=(ROLE_MAIN,),
        value=lambda link: link.source,
    ),
    LinkSensorDescription(
        key="latency",
        translation_key="latency",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        roles=(ROLE_REMOTE,),
        value=lambda link: link.latency,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[LinkState],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors that fit this site's role, and those that are shared."""
    if isinstance(site := entry.runtime_data, Site):
        site.mirror.register_platform("sensor", MirrorSensor, async_add_entities)
    async_add_entities(
        LinkSensor("sensor", entry, description)
        for description in SENSORS
        if entry.data[CONF_ROLE] in description.roles
    )


class LinkSensor(LinkEntity, SensorEntity):
    """One value from the connection state."""

    entity_description: LinkSensorDescription

    @property
    def native_value(self) -> StateType | datetime:
        """Return the value."""
        return self.entity_description.value(self.link)


class MirrorSensor(MirrorEntity, SensorEntity):
    """A sensor at the remote site."""

    @property
    def device_class(self) -> SensorDeviceClass | None:
        """Return the device class, except the one that needs a list of options."""
        found = self.device_class_from(SensorDeviceClass)
        return None if found is SensorDeviceClass.ENUM else found

    @property
    def state_class(self) -> SensorStateClass | None:
        """Return the state class."""
        try:
            return SensorStateClass(self.remote.attributes.get("state_class"))
        except ValueError:
            return None

    @property
    def native_unit_of_measurement(self) -> str | None:
        """Return the unit."""
        unit = self.remote.attributes.get("unit_of_measurement")
        return unit[:30] if isinstance(unit, str) else None

    @property
    def native_value(self) -> StateType | datetime | date:
        """Return the value in the type Home Assistant expects."""
        if (state := self.remote_state) is None:
            return None
        if self.device_class is SensorDeviceClass.TIMESTAMP:
            return dt_util.parse_datetime(state)
        if self.device_class is SensorDeviceClass.DATE:
            return dt_util.parse_date(state)
        if not (
            self.device_class or self.state_class or self.native_unit_of_measurement
        ):
            return state
        try:
            number = float(state)
        except ValueError:
            return None
        if not isfinite(number):
            return None
        return int(state) if state.lstrip("-").isdecimal() else number
