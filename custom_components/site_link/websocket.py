"""Commands for the status page: show and change what is shared."""

import asyncio
from typing import Any

import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .check import async_test
from .const import CONF_CONTROL, CONF_SHARE, DOMAIN
from .hub import Site
from .manage import ManageError, catalog, change_sharing
from .mirror import mirror_unique_id
from .state import LinkState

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
            items = catalog(hass, entry, local=True)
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
            change_sharing(hass, entry, share, control, local=True)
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


@websocket_api.websocket_command(
    {vol.Required("type"): "site_link/status/subscribe", vol.Required("entry_id"): str}
)
@callback
def ws_subscribe_status(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Follow a connection live, at most one message per second."""
    try:
        entry = _entry(hass, msg)
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    online = er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, f"{entry.entry_id}_online"
    )
    if not online or not connection.user.permissions.check_entity(online, POLICY_READ):
        raise Unauthorized
    link: LinkState = entry.runtime_data
    waiting: asyncio.TimerHandle | None = None
    sent = 0.0

    @callback
    def send() -> None:
        nonlocal waiting, sent
        waiting, sent = None, hass.loop.time()
        seen = link.last_contact
        # An age, because the clock in the browser may be wrong.
        age = (dt_util.utcnow() - seen).total_seconds() if seen else None
        connection.send_event(
            msg["id"],
            {
                "closed": link.closed,
                "status": link.status,
                "age": age,
                "latency": link.latency,
                "next_attempt": link.next_attempt,
            },
        )

    @callback
    def changed() -> None:
        nonlocal waiting
        if not waiting:
            waiting = hass.loop.call_at(max(sent + 1, hass.loop.time()), send)

    stop = link.add_live_listener(changed)

    @callback
    def unsubscribe() -> None:
        stop()
        if waiting:
            waiting.cancel()

    connection.subscriptions[msg["id"]] = unsubscribe
    connection.send_result(msg["id"])
    send()


@websocket_api.websocket_command(
    {
        vol.Required("type"): "site_link/restart",
        vol.Required("entry_id"): str,
        vol.Required("target"): vol.In(["core", "host"]),
        vol.Optional("code"): vol.All(str, vol.Length(max=20)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_restart(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Ask a remote site to restart."""
    try:
        site = _entry(hass, msg).runtime_data
        if not isinstance(site, Site):
            raise ManageError("unknown_site")
        await site.async_restart(msg["target"], msg.get("code", ""))
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): "site_link/check_updates", vol.Required("entry_id"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_check_updates(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Ask a remote site to look for updates."""
    try:
        site = _entry(hass, msg).runtime_data
        if not isinstance(site, Site):
            raise ManageError("unknown_site")
        await site.async_check_updates()
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): "site_link/install_update",
        vol.Required("entry_id"): str,
        vol.Required("key"): vol.All(str, vol.Length(max=255)),
        vol.Optional("backup", default=True): bool,
        vol.Optional("code"): vol.All(str, vol.Length(max=20)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_install_update(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Ask a remote site to install one of its updates."""
    try:
        site = _entry(hass, msg).runtime_data
        if not isinstance(site, Site):
            raise ManageError("unknown_site")
        await site.async_install_update(msg["key"], msg["backup"], msg.get("code", ""))
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): "site_link/history", vol.Required("entry_id"): str}
)
@callback
def ws_history(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return how long the connection was up, per hour and per day."""
    try:
        entry = _entry(hass, msg)
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    online = er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, f"{entry.entry_id}_online"
    )
    if not online or not connection.user.permissions.check_entity(online, POLICY_READ):
        raise Unauthorized
    link: LinkState = entry.runtime_data
    if link.history is None:
        connection.send_result(msg["id"], {"hours": [], "days": [], "now": 0})
        return
    connection.send_result(msg["id"], link.history.export())


@websocket_api.websocket_command(
    {vol.Required("type"): "site_link/test", vol.Required("entry_id"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_test(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Test a connection."""
    try:
        link = _entry(hass, msg).runtime_data
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"], await async_test(hass, link))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "site_link/picture",
        vol.Required("entity_id"): str,
        vol.Optional("new", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_picture(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Make sure there is a picture, and tell when it was taken."""
    if not connection.user.permissions.check_entity(msg["entity_id"], POLICY_READ):
        raise Unauthorized
    entity = er.async_get(hass).async_get(msg["entity_id"])
    try:
        if not entity or entity.platform != DOMAIN or entity.domain != "camera":
            raise ManageError("unknown_site")
        entry = _entry(hass, {"entry_id": entity.config_entry_id})
    except ManageError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    remote_id = entity.unique_id.removeprefix(mirror_unique_id(entry, ""))
    error = await entry.runtime_data.async_picture(remote_id, msg["new"])
    picture = entry.runtime_data.pictures.get(remote_id)
    connection.send_result(
        msg["id"], {"taken": picture.taken if picture else None, "problem": error}
    )


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register the commands."""
    for command in (
        ws_list,
        ws_open,
        ws_picture,
        ws_save,
        ws_remove,
        ws_subscribe_status,
        ws_history,
        ws_restart,
        ws_check_updates,
        ws_install_update,
        ws_test,
    ):
        websocket_api.async_register_command(hass, command)
