"""Actions: reconnect now, try again in some hours, test, and restart a remote site."""

import voluptuous as vol

from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service

from .check import async_test
from .client import MainLink
from .const import DOMAIN, MAX_PAUSE_HOURS
from .hub import Site
from .manage import ManageError
from .state import LinkState

_ENTRY = {vol.Required(ATTR_CONFIG_ENTRY_ID): cv.string}


def _link(call: ServiceCall) -> LinkState:
    """Return the connection an action is meant for."""
    for entry in call.hass.config_entries.async_loaded_entries(DOMAIN):
        if entry.entry_id == call.data[ATTR_CONFIG_ENTRY_ID]:
            return entry.runtime_data
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="unknown_site"
    )


async def _reconnect(call: ServiceCall) -> None:
    await _link(call).async_reconnect()


async def _pause(call: ServiceCall) -> None:
    link = _link(call)
    if not isinstance(link, MainLink):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="pause_on_remote"
        )
    await link.async_pause(call.data["hours"])


async def _test(call: ServiceCall) -> ServiceResponse:
    return await async_test(call.hass, _link(call))


async def _restart(call: ServiceCall) -> None:
    site = _link(call)
    if not isinstance(site, Site):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="restart_on_remote"
        )
    try:
        await site.async_restart(call.data["target"], call.data.get("code", ""))
    except ManageError as err:
        key = _RESTART_ERRORS.get(str(err), "failed")
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key=key,
            translation_placeholders={"name": site.entry.title},
        ) from err


# What the remote site answered, and what to tell the user.
_RESTART_ERRORS = {
    "restart_off": "restart_off",
    "wrong_code": "restart_wrong_code",
    "locked": "restart_locked",
    "manage_off": "restart_manage_off",
    "config_invalid": "restart_config_invalid",
    "offline": "offline",
    "no_answer": "no_answer",
}


@callback
def async_register_services(hass: HomeAssistant) -> None:
    """Register the actions."""
    async_register_admin_service(
        hass, DOMAIN, "reconnect", _reconnect, vol.Schema(_ENTRY)
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        "test",
        _test,
        vol.Schema(_ENTRY),
        supports_response=SupportsResponse.ONLY,
    )
    hours = vol.All(vol.Coerce(float), vol.Range(0.25, MAX_PAUSE_HOURS))
    async_register_admin_service(
        hass,
        DOMAIN,
        "pause",
        _pause,
        vol.Schema({**_ENTRY, vol.Required("hours"): hours}),
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        "restart",
        _restart,
        vol.Schema(
            {
                **_ENTRY,
                vol.Optional("target", default="core"): vol.In(["core", "host"]),
                vol.Optional("code"): vol.All(cv.string, vol.Length(max=20)),
            }
        ),
    )
