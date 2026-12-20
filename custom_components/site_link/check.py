"""Test a connection, and say what is wrong in a way that helps to fix it."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from aiohttp import ClientError

from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from .channel import ChannelError
from .client import BOOT_ID, ConnectError, MainLink, connect_problem, open_channel
from .const import (
    CONF_PEER_KEY,
    HANDSHAKE_TIMEOUT,
    MAX_CLOCK_DIFFERENCE,
    PATH_CONNECT,
    PROTOCOL_VERSION,
)
from .hub import Site
from .state import LinkState, Status

type Step = dict[str, Any]


def own_url(hass: HomeAssistant) -> str | None:
    """Return the address that remote sites use for this main site."""
    try:
        return get_url(hass, allow_internal=False, prefer_cloud=True, require_ssl=True)
    except NoURLAvailableError:
        pass
    try:
        return get_url(hass, allow_external=False)
    except NoURLAvailableError:
        return None


def _step(key: str, problem: str | None = None, value: Any = None) -> Step:
    return {"key": key, "ok": problem is None, "problem": problem, "value": value}


def _clock(other: Any, here: float) -> Step | None:
    """Compare the clocks, which codes depend on."""
    if not isinstance(other, int | float):
        return None
    difference = abs(other - here)
    if difference <= MAX_CLOCK_DIFFERENCE:
        return _step("clock")
    return _step("clock", "clock", round(min(difference, 1e9)))


async def async_test(hass: HomeAssistant, link: LinkState) -> dict[str, Any]:
    """Test a connection from this side."""
    if isinstance(link, MainLink):
        steps = await _test_from_remote(hass, link)
    else:
        assert isinstance(link, Site)
        steps = await _test_from_main(hass, link)
    return {
        "ok": all(step["ok"] for step in steps),
        "time": dt_util.utcnow().isoformat(),
        "steps": steps,
    }


async def _test_from_remote(hass: HomeAssistant, link: MainLink) -> list[Step]:
    data = link.entry.data
    steps: list[Step] = []
    try:
        async with open_channel(
            hass, link.hub, data[CONF_URL], data[CONF_PEER_KEY]
        ) as channel:
            steps += [_step("address"), _step("identity")]
            started = time.monotonic()
            await channel.send("test", version=PROTOCOL_VERSION, boot=BOOT_ID)
            async with asyncio.timeout(HANDSHAKE_TIMEOUT):
                answer = await channel.receive()
            took = time.monotonic() - started
    except ConnectError as err:
        return [_step("address", str(err)), *_live(link)]
    except (ChannelError, TimeoutError):
        if not steps:
            return [_step("address"), _step("identity", "identity"), *_live(link)]
        return [*steps, _step("answer", "no_answer"), *_live(link)]

    if answer["type"] in ("revoked", "retry"):
        return [*steps, _step("pairing", answer["type"])]
    steps += [_step("pairing"), _step("answer", value=round(took * 1000))]
    if clock := _clock(answer.get("time"), time.time() - took / 2):
        steps.append(clock)
    if link.status is Status.WAITING:
        # It works again, so there is no reason to wait for the next attempt.
        await link.async_reconnect()
        return [*steps, _step("live", "reconnecting")]
    return [*steps, *_live(link)]


def _live(link: LinkState) -> list[Step]:
    """Say if the real connection is up."""
    if link.online:
        return [_step("live")]
    if link.status is Status.PAUSED and link.next_attempt:
        return [_step("live", "paused", link.next_attempt.isoformat())]
    seen = link.last_contact.isoformat() if link.last_contact else None
    return [_step("live", "offline" if seen else "never", seen)]


async def _test_from_main(hass: HomeAssistant, link: Site) -> list[Step]:
    steps: list[Step] = []
    if link.online and link.can_test:
        started = time.monotonic()
        if error := await link.async_ping():
            steps.append(_step("answer", error))
        else:
            took = time.monotonic() - started
            steps.append(_step("answer", value=round(took * 1000)))
            if clock := _clock(link.remote_time, time.time() - took / 2):
                steps.append(clock)
            steps.append(_step("shared", value=len(link.mirror.entities)))
    else:
        steps += _live(link)
        if link.online:
            steps.append(_step("answer", "old_version"))
    return [*steps, await _test_own_address(hass)]


async def _test_own_address(hass: HomeAssistant) -> Step:
    """Check that remote sites can reach this main site at its address."""
    if not (url := own_url(hass)):
        return _step("own_address", "no_url")
    try:
        async with (
            asyncio.timeout(HANDSHAKE_TIMEOUT),
            async_get_clientsession(hass).get(
                f"{url}{PATH_CONNECT}", allow_redirects=False
            ) as response,
        ):
            # Our endpoint only accepts WebSockets, and says so.
            if response.status == 400:
                return _step("own_address")
            return _step("own_address", "not_found")
    except (ClientError, TimeoutError, OSError) as err:
        return _step("own_address", connect_problem(err))
