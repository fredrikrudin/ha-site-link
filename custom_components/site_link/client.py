"""Remote site: connects out to the main site and stays connected."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
import ipaddress
import logging
import random
import secrets
import time
from typing import Any

from aiohttp import (
    ClientConnectorCertificateError,
    ClientConnectorDNSError,
    ClientConnectorError,
    ClientConnectorSSLError,
    ClientError,
    ClientOSError,
    ClientWSTimeout,
    ServerDisconnectedError,
    WSServerHandshakeError,
)
from yarl import URL

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .channel import ChannelError, SecureChannel, handshake
from .const import (
    BACKOFF_MAX,
    BACKOFF_MIN,
    CONF_PEER_KEY,
    DOMAIN,
    HANDSHAKE_TIMEOUT,
    MAX_MESSAGE,
    PATH_CONNECT,
    PATH_PAIR,
    PING_INTERVAL,
    PONG_TIMEOUT,
    PROTOCOL_VERSION,
    STABLE_AFTER,
)
from .hub import Hub
from .manage import Manager, async_can_manage
from .picture import PictureSender
from .restart import Restarter
from .share import Sharer
from .state import LinkState, Status
from .updates import Updater

_LOGGER = logging.getLogger(__name__)
# Changes at every start. Lets the main site notice two copies of one site.
BOOT_ID = secrets.token_hex(8)


# Shared address space, which Tailscale uses.
_VPN = ipaddress.ip_network("100.64.0.0/10")


class InvalidUrl(Exception):
    """The address cannot be used."""


class ConnectError(ChannelError):
    """There was no connection to the main site. The text is a translation key."""


def connect_problem(err: Exception) -> str:
    """Say what went wrong, in a way that helps to fix it."""
    match err:
        case ClientConnectorDNSError():
            return "dns"
        case ClientConnectorCertificateError():
            return "certificate"
        case WSServerHandshakeError(status=404):
            return "not_found"
        case TimeoutError():
            return "timeout"
        case (
            ClientConnectorSSLError()
            | ServerDisconnectedError()
            | ClientConnectorError(os_error=ConnectionResetError())
        ):
            # Nabu Casa does this while the main site is not connected to it.
            return "closed"
        case ClientConnectorError():
            return "refused"
        case ClientOSError():
            return "closed"
    return "other"


class Revoked(Exception):
    """The main site no longer knows this site."""


def normalize_url(text: str) -> str:
    """Return scheme, host and port.

    Plain HTTP only for addresses on the local network or a VPN. The connection is
    encrypted and both sites are checked anyway, but HTTPS shows the right name
    while pairing.
    """
    text = text.strip()
    if "://" not in text:
        text = f"https://{text}"
    try:
        url = URL(text)
        host, _ = url.host, url.port
    except ValueError as err:
        raise InvalidUrl from err
    if not host or url.scheme not in ("http", "https") or url.user:
        raise InvalidUrl
    if url.scheme == "http":
        try:
            address = ipaddress.ip_address(host)
            local = address.is_private or address in _VPN
        except ValueError:
            local = host == "localhost" or host.endswith((".local", ".ts.net"))
        if not local:
            raise InvalidUrl
    return str(url.origin())


@asynccontextmanager
async def open_channel(
    hass: HomeAssistant, hub: Hub, url: str, peer_key: str | None = None
) -> AsyncIterator[SecureChannel]:
    """Connect to the main site: to pair, or with peer_key as a paired site."""
    try:
        async with asyncio.timeout(HANDSHAKE_TIMEOUT * 2):
            ws = await async_get_clientsession(hass).ws_connect(
                f"{url}{PATH_CONNECT if peer_key else PATH_PAIR}",
                max_msg_size=MAX_MESSAGE,
                timeout=ClientWSTimeout(ws_close=5),
            )
    except (ClientError, TimeoutError, OSError) as err:
        raise ConnectError(connect_problem(err)) from err
    try:
        yield await handshake(
            ws,
            private=hub.private,
            initiator=True,
            pairing=peer_key is None,
            peer_key=peer_key,
        )
    finally:
        await ws.close()


async def say_hello(channel: SecureChannel) -> dict[str, Any]:
    """Introduce this site and wait to be let in."""
    await channel.send("hello", version=PROTOCOL_VERSION, boot=BOOT_ID)
    async with asyncio.timeout(HANDSHAKE_TIMEOUT):
        answer = await channel.receive()
    if answer["type"] == "revoked":
        raise Revoked
    if answer["type"] != "welcome":
        raise ChannelError(f"main site answered {answer['type']}")
    return answer


class MainLink(LinkState):
    """The connection from this remote site to its main site."""

    def __init__(self, hass: HomeAssistant, hub: Hub, entry: ConfigEntry) -> None:
        """Initialize."""
        super().__init__()
        self.hass = hass
        self.hub = hub
        self.entry = entry
        self._channel: SecureChannel | None = None
        self._sharer: Sharer | None = None
        self._updater: Updater | None = None
        self._wake = asyncio.Event()
        self._pause_until: datetime | None = None

    @callback
    def options_changed(self) -> None:
        """Apply new choices, without a new connection."""
        if self._sharer:
            self._sharer.update()
        if self._updater:
            self._updater.options_changed()
        self.notify()

    async def async_reconnect(self) -> None:
        """Connect now, also when paused or revoked."""
        self._pause_until = None
        self._wake.set()
        if self._channel:
            await self._channel.close()

    async def async_pause(self, hours: float) -> None:
        """Disconnect, and try again after some hours."""
        self._pause_until = until = dt_util.utcnow() + timedelta(hours=hours)
        self._wake.set()
        if channel := self._channel:
            try:
                await channel.send("pausing", until=until.timestamp())
            except ChannelError:
                pass
            await channel.close()

    async def _wait(self, seconds: float | None) -> bool:
        """Wait for the time to pass, or for someone to ask for a change."""
        try:
            async with asyncio.timeout(seconds):
                await self._wake.wait()
        except TimeoutError:
            return False
        return True

    async def run(self) -> None:
        """Stay connected until cancelled or revoked."""
        ir.async_delete_issue(self.hass, DOMAIN, f"revoked_{self.entry.entry_id}")
        delay = BACKOFF_MIN
        while True:
            while until := self._pause_until:
                left = (until - dt_util.utcnow()).total_seconds()
                if left <= 0:
                    self._pause_until = None
                    break
                self._wake.clear()
                self.set_status(Status.PAUSED, until)
                await self._wait(left)
            self._wake.clear()
            self.set_status(Status.CONNECTING)
            started = time.monotonic()
            try:
                await self._connect_once()
            except Revoked:
                _LOGGER.warning("%s has ended the pairing", self.entry.title)
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    f"revoked_{self.entry.entry_id}",
                    is_fixable=False,
                    severity=ir.IssueSeverity.ERROR,
                    translation_key="revoked",
                    translation_placeholders={"name": self.entry.title},
                )
                self.set_status(Status.REVOKED)
                await self._wait(None)
                ir.async_delete_issue(
                    self.hass, DOMAIN, f"revoked_{self.entry.entry_id}"
                )
                delay = BACKOFF_MIN
                continue
            except (ChannelError, TimeoutError) as err:
                _LOGGER.debug("Connection to %s: %s", self.entry.title, err)
            finally:
                self._channel = None
                if self.online is not False:
                    self.set_offline()
            if time.monotonic() - started > STABLE_AFTER:
                delay = BACKOFF_MIN
            # Spread out, so many sites do not return at the same moment.
            seconds = delay * random.uniform(0.7, 1.3)
            if not self._wake.is_set():
                self.set_status(
                    Status.WAITING, dt_util.utcnow() + timedelta(seconds=seconds)
                )
            asked = await self._wait(seconds)
            delay = BACKOFF_MIN if asked else min(delay * 2, BACKOFF_MAX)

    async def _connect_once(self) -> None:
        data = self.entry.data
        async with open_channel(
            self.hass, self.hub, data[CONF_URL], data[CONF_PEER_KEY]
        ) as channel:
            welcome = await say_hello(channel)
            if self._pause_until:
                return
            self._channel = channel
            sharer = self._sharer = Sharer(self.hass, self.entry, channel)
            manager = Manager(self.hass, self.entry, channel, self.hub.checker)
            restarter = Restarter(self.hass, self.entry, channel, self.hub.checker)
            updater = self._updater = Updater(
                self.hass, self.entry, channel, self.hub.checker
            )
            pictures = PictureSender(self.hass, self.entry, channel, sharer)
            sharer.set_clock(welcome.get("time"))
            self.set_online()
            sending = self.hass.async_create_background_task(
                sharer.run(lambda: async_can_manage(self.hass, self.entry)),
                "site_link sharing",
            )
            updating = self.hass.async_create_background_task(
                updater.run(), "site_link updates"
            )
            try:
                await self._listen(
                    channel, sharer, manager, pictures, restarter, updater
                )
            finally:
                self._sharer = None
                self._updater = None
                sending.cancel()
                updating.cancel()
                sharer.stop()
                pictures.stop()

    async def _listen(
        self,
        channel: SecureChannel,
        sharer: Sharer,
        manager: Manager,
        pictures: PictureSender,
        restarter: Restarter,
        updater: Updater,
    ) -> None:
        """Handle messages, and check that the main site still answers."""
        ping_sent: float | None = None
        ping_wall = 0.0
        wait = 1  # the first one soon, to know the response time
        while True:
            try:
                async with asyncio.timeout(wait if ping_sent is None else PONG_TIMEOUT):
                    message = await channel.receive()
            except TimeoutError:
                if ping_sent is not None:
                    raise ChannelError("no answer") from None
                ping_sent, ping_wall = time.monotonic(), time.time()
                await channel.send("ping")
                wait = PING_INTERVAL
                continue
            self.touch()
            if message["type"] == "command":
                sharer.handle_command(message)
            elif message["type"] in ("manage_open", "manage_save", "manage_remove"):
                manager.handle(message)
            elif message["type"] == "restart":
                restarter.handle(message)
            elif message["type"] in ("check_updates", "install_update"):
                updater.handle(message)
            elif message["type"] == "take_picture":
                pictures.handle(message)
            elif message["type"] == "test":
                await channel.send(
                    "result", id=message.get("id"), error=None, time=time.time()
                )
            elif message["type"] == "pong" and ping_sent is not None:
                self.latency = round((time.monotonic() - ping_sent) * 1000)
                # A pong that was stuck on the way says nothing about the clock.
                if abs(time.time() - ping_wall) < 5:
                    sharer.set_clock(message.get("time"))
                ping_sent = None
                await channel.send("latency", value=self.latency)
                self.notify()


async def async_say_goodbye(
    hass: HomeAssistant, hub: Hub, data: Mapping[str, Any]
) -> None:
    """Tell the main site that this site was removed on purpose, if it answers."""
    try:
        async with (
            asyncio.timeout(5),
            open_channel(hass, hub, data[CONF_URL], data[CONF_PEER_KEY]) as channel,
        ):
            await channel.send("leaving")
    except (ChannelError, TimeoutError):
        _LOGGER.debug("Could not tell the main site that this site was removed")
