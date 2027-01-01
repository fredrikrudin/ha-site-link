"""Remote Site Monitor: follow another Home Assistant from this one."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.typing import ConfigType

from .client import MainLink, async_say_goodbye
from .const import (
    CONF_PEER_KEY,
    CONF_ROLE,
    DOMAIN,
    PLATFORMS,
    ROLE_MAIN,
    ROLE_REMOTE,
    STARTUP_GRACE,
)
from .frontend import async_register_frontend, async_remove_frontend
from .history import StatusLog, async_remove_history
from .hub import Site, async_get_hub
from .saver import AutoSaver
from .services import async_register_services
from .state import LinkState
from .websocket import async_register_commands

type SiteLinkConfigEntry = ConfigEntry[LinkState]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up what does not depend on a paired site."""
    async_register_services(hass)
    async_register_commands(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SiteLinkConfigEntry) -> bool:
    """Set up the connection to one other site."""
    hub = await async_get_hub(hass)
    await async_register_frontend(hass)
    link = (
        Site(hass, entry)
        if entry.data[CONF_ROLE] == ROLE_MAIN
        else MainLink(hass, hub, entry)
    )
    hub.follow_seen(entry.entry_id, link)
    entry.runtime_data = link
    link.history = StatusLog(hass, entry.entry_id, link)
    await link.history.async_load()
    link.history.start()
    entry.async_on_unload(link.history.stop)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_changed))
    entry.async_on_unload(async_call_later(hass, STARTUP_GRACE, link.end_grace))

    if isinstance(link, Site):
        hub.sites[entry.data[CONF_PEER_KEY]] = link
        hub.pending.pop(entry.data[CONF_PEER_KEY], None)
        hub.accepting = True

        async def stop(_event: Event) -> None:
            await link.disconnect()

        entry.async_on_unload(
            hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop)
        )
    else:
        saver = AutoSaver(hass, entry)
        entry.async_on_unload(saver.stop)
        entry.async_on_unload(
            entry.add_update_listener(lambda _hass, _entry: _async_saver(saver))
        )
        entry.async_create_background_task(hass, link.run(), f"site_link {entry.title}")
    return True


async def _async_saver(saver: AutoSaver) -> None:
    saver.update()


async def _async_options_changed(
    hass: HomeAssistant, entry: SiteLinkConfigEntry
) -> None:
    """Apply new choices at once."""
    entry.runtime_data.options_changed()


async def async_unload_entry(hass: HomeAssistant, entry: SiteLinkConfigEntry) -> bool:
    """Disconnect. Background tasks are cancelled by Home Assistant."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    entry.runtime_data.close()
    if isinstance(entry.runtime_data, Site):
        hub = await async_get_hub(hass)
        hub.sites.pop(entry.data[CONF_PEER_KEY], None)
        await entry.runtime_data.disconnect()
    return True


async def async_remove_entry(hass: HomeAssistant, entry: SiteLinkConfigEntry) -> None:
    """Clean up. A site removed on the main side is told when it reconnects."""
    for key in ("revoked", "site_left", "duplicate_site"):
        ir.async_delete_issue(hass, DOMAIN, f"{key}_{entry.entry_id}")
    hub = await async_get_hub(hass)
    hub.forget_seen(entry.entry_id)
    await async_remove_history(hass, entry.entry_id)
    if entry.data[CONF_ROLE] == ROLE_REMOTE:
        await async_say_goodbye(hass, hub, entry.data)
    if not hass.config_entries.async_entries(DOMAIN):
        async_remove_frontend(hass)
