"""The status page in the sidebar, and the dashboard cards."""

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.loader import async_get_integration
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN, NAME

PANEL_PATH = "remote-sites"
_STATIC_URL = f"/{DOMAIN}_static"
_DATA_URL: HassKey[str] = HassKey(f"{DOMAIN}_frontend")


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Serve the files once, and show the page."""
    if not (url := hass.data.get(_DATA_URL)):
        version = (await async_get_integration(hass, DOMAIN)).version
        url = hass.data[_DATA_URL] = f"{_STATIC_URL}/rsm.js?v={version}"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(_STATIC_URL, str(Path(__file__).parent / "www"), False)]
        )
        frontend.add_extra_js_url(hass, url)
    if PANEL_PATH not in hass.data.get(frontend.DATA_PANELS, {}):
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_PATH,
            webcomponent_name="rsm-panel",
            sidebar_title=NAME,
            sidebar_icon="mdi:home-group",
            module_url=url,
            require_admin=True,
        )


@callback
def async_remove_frontend(hass: HomeAssistant) -> None:
    """Hide the page when the last site is removed."""
    frontend.async_remove_panel(hass, PANEL_PATH, warn_if_unknown=False)
