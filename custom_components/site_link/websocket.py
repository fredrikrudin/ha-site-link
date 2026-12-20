"""Commands for the status page: show and change what is shared."""

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import CONF_CONTROL, CONF_SHARE, DOMAIN
from .hub import Site
from .manage import ManageError, catalog, change_sharing

_IDS = [str]


def _entry(hass: HomeAssistant, msg: dict[str, Any]):
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        if entry.entry_id == msg["entry_id"]:
            return entry
    raise ManageError("unknown_site")


@websocket_api.websocket_command(
    {vol.Required("type"): "site_link/sharing/list", vol.Required("entry_id"): str}
)
@websocket_api.require_admin
@callback
def ws_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return what a remote site shares with this main site."""
    try:
        site = _entry(hass, msg).runtime_data
        if not isinstance(site, Site):
            raise ManageError("unknown_site")
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    items = [
        {"id": e.id, "name": e.name, "level": "control" if e.control else "show"}
        for e in site.mirror.entities.values()
    ]
    connection.send_result(
        msg["id"], {"items": items, "manage": site.can_manage, "online": site.online}
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "site_link/sharing/open",
        vol.Required("entry_id"): str,
        vol.Optional("code"): vol.All(str, vol.Length(max=20)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_open(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return everything that can be shared. From the main site, with a code."""
    try:
        entry = _entry(hass, msg)
        if isinstance(site := entry.runtime_data, Site):
            items = await site.async_manage_open(msg.get("code", ""))
        else:
            items = catalog(hass, entry)
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"], {"items": items})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "site_link/sharing/save",
        vol.Required("entry_id"): str,
        vol.Required(CONF_SHARE): _IDS,
        vol.Required(CONF_CONTROL): _IDS,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save the choice."""
    share, control = msg[CONF_SHARE], msg[CONF_CONTROL]
    try:
        entry = _entry(hass, msg)
        if isinstance(site := entry.runtime_data, Site):
            await site.async_manage("manage_save", share=share, control=control)
        else:
            change_sharing(hass, entry, share, control)
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): "site_link/sharing/remove",
        vol.Required("entry_id"): str,
        vol.Required("entities"): _IDS,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_remove(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Stop showing some entities on this main site."""
    try:
        site = _entry(hass, msg).runtime_data
        if not isinstance(site, Site):
            raise ManageError("unknown_site")
        await site.async_manage("manage_remove", entities=msg["entities"])
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"])


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register the commands."""
    for command in (ws_list, ws_open, ws_save, ws_remove):
        websocket_api.async_register_command(hass, command)
