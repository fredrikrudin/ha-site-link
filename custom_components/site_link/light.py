"""Lights the remote site lets this site control."""

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_HS_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .hub import Site
from .mirror import MirrorEntity
from .state import LinkState

# Every way of setting a color is sent as hue and saturation.
_MODES = {
    "brightness": ColorMode.BRIGHTNESS,
    "white": ColorMode.BRIGHTNESS,
    "color_temp": ColorMode.COLOR_TEMP,
    "hs": ColorMode.HS,
    "xy": ColorMode.HS,
    "rgb": ColorMode.HS,
    "rgbw": ColorMode.HS,
    "rgbww": ColorMode.HS,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[LinkState],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add lights when they are shared."""
    if isinstance(site := entry.runtime_data, Site):
        site.mirror.register_platform("light", MirrorLight, async_add_entities)


class MirrorLight(MirrorEntity, LightEntity):
    """A light at the remote site."""

    def _number(self, key: str, low: int, high: int) -> int | None:
        value = self.remote.attributes.get(key)
        if isinstance(value, int | float) and low <= value <= high:
            return round(value)
        return None

    @property
    def supported_color_modes(self) -> set[ColorMode]:
        """Return the modes in the form Home Assistant accepts."""
        modes = self.remote.attributes.get("supported_color_modes")
        found = {
            _MODES[m]
            for m in (modes if isinstance(modes, list) else [])
            if isinstance(m, str) and m in _MODES
        }
        if len(found) > 1:
            found.discard(ColorMode.BRIGHTNESS)
        return found or {ColorMode.ONOFF}

    @property
    def color_mode(self) -> ColorMode:
        """Return the current mode."""
        mode = _MODES.get(str(self.remote.attributes.get("color_mode")))
        supported = self.supported_color_modes
        return mode if mode in supported else min(supported)

    @property
    def brightness(self) -> int | None:
        """Return the brightness."""
        return self._number("brightness", 0, 255)

    @property
    def color_temp_kelvin(self) -> int | None:
        """Return the color temperature."""
        return self._number("color_temp_kelvin", 1000, 20000)

    @property
    def min_color_temp_kelvin(self) -> int:
        """Return the warmest color temperature."""
        return self._number("min_color_temp_kelvin", 1000, 20000) or 2000

    @property
    def max_color_temp_kelvin(self) -> int:
        """Return the coldest color temperature."""
        return self._number("max_color_temp_kelvin", 1000, 20000) or 6500

    @property
    def hs_color(self) -> tuple[float, float] | None:
        """Return the color."""
        match self.remote.attributes.get("hs_color"):
            case [int() | float() as hue, int() | float() as saturation]:
                return (hue, saturation)
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on, or change brightness or color."""
        keys = (ATTR_BRIGHTNESS, ATTR_COLOR_TEMP_KELVIN, ATTR_HS_COLOR)
        await super().async_turn_on(**{k: kwargs[k] for k in keys if k in kwargs})
