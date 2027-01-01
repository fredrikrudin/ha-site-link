"""Main site: the identity key, the pairing window and incoming connections."""

from __future__ import annotations

import asyncio
from base64 import b64decode
from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus
from itertools import count
import json
import logging
import secrets
import time
from typing import Any

from aiohttp import web

from homeassistant.components import persistent_notification
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.singleton import singleton
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, slugify
from homeassistant.util.hass_dict import HassKey

from .channel import ChannelError, SecureChannel, handshake, new_private_key, public_key
from .const import (
    COMMAND_TIMEOUT,
    CONF_PEER_KEY,
    CONF_ROLE,
    DOMAIN,
    DOWNLOAD_TIME,
    GUIDE_FILE,
    HANDSHAKE_TIMEOUT,
    MANAGE_TIMEOUT,
    MAX_CATALOG,
    MAX_CODE_ATTEMPTS,
    MAX_HANDSHAKES,
    MAX_MESSAGE,
    MAX_PAIR_SESSIONS,
    MAX_PAUSE_HOURS,
    MAX_PICTURE,
    NAME,
    PACKAGE_FORMAT,
    PAIRING_WINDOW,
    PATH_CONNECT,
    PATH_PACKAGE,
    PATH_PAIR,
    PENDING_GRACE,
    PICTURE_AGE,
    PICTURE_TIMEOUT,
    PROTOCOL_VERSION,
    ROLE_MAIN,
    SAVING_AGE,
    SERVER_TIMEOUT,
)
from .guide import connection_guide
from .manage import ManageError
from .mfa import CodeChecker
from .mirror import Mirror
from .state import LinkState, Status

_LOGGER = logging.getLogger(__name__)
_PICTURE_ERRORS = ("offline", "no_answer", "not_allowed", "too_soon", "no_picture")
DATA_HUB: HassKey[Hub] = HassKey(DOMAIN)


def clean_name(value: Any) -> str:
    """Make a name sent by the other side safe to show."""
    text = "".join(c for c in str(value or "") if c.isalnum() or c in " -_.'")
    return text.strip()[:40] or "?"


def parse_pause(value: Any) -> datetime | None:
    """Return until when a site is paused, if it is a sensible time."""
    if not isinstance(value, int | float):
        return None
    now = time.time()
    latest = now + (MAX_PAUSE_HOURS + 1) * 3600
    return dt_util.utc_from_timestamp(value) if now < value < latest else None


@dataclass(frozen=True, slots=True)
class Picture:
    """A still picture, and when it arrived."""

    content: bytes
    taken: datetime


class PairSession:
    """One remote site that is waiting to be approved."""

    def __init__(self, channel: SecureChannel, name: str, code: str) -> None:
        """Initialize."""
        loop = asyncio.get_running_loop()
        self.channel = channel
        self.name = name
        self.code = code
        self.decision: asyncio.Future[bool] = loop.create_future()
        self.result: asyncio.Future[bool] = loop.create_future()


class PairingWindow:
    """The few minutes in which new sites may ask to be paired."""

    def __init__(self) -> None:
        """Open the window."""
        self.deadline = time.monotonic() + PAIRING_WINDOW
        self.attempts = MAX_CODE_ATTEMPTS
        self.sessions: list[PairSession] = []
        self.connecting = 0

    @property
    def remaining(self) -> float:
        """Seconds left."""
        return self.deadline - time.monotonic()

    @property
    def is_open(self) -> bool:
        """Return if sites may still pair."""
        return self.remaining > 0 and self.attempts > 0

    def new_code(self) -> str:
        """Create a code that no other waiting site has."""
        used = {session.code for session in self.sessions}
        while (code := f"{secrets.randbelow(1_000_000):06}") in used:
            pass
        return code

    @callback
    def check(self, entered: str) -> PairSession | None:
        """Find the site showing this code. Every miss uses up an attempt."""
        digits = "".join(c for c in entered if c in "0123456789")
        for session in self.sessions:
            if secrets.compare_digest(session.code, digits):
                return session
        self.attempts -= 1
        return None

    @callback
    def close(self) -> None:
        """Close the window and turn away everyone who is still waiting."""
        self.deadline = 0
        for session in self.sessions:
            if not session.decision.done():
                session.decision.set_result(False)


class Site(LinkState):
    """A paired remote site, as seen from the main site."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize."""
        super().__init__()
        self.hass = hass
        self.entry = entry
        self._channel: SecureChannel | None = None
        self._boot: str | None = None
        self._pause_until: datetime | None = None
        self._old_boots: set[str] = set()
        self._command_ids = count(1)
        self._results: dict[int, asyncio.Future[str | None]] = {}
        self._catalogs: dict[int, list[dict[str, str]]] = {}
        self.can_manage = False
        self.can_test = False
        self.saving = False
        self.can_restart = "off"
        self.restart_code = True
        self.restarting = False
        self.updates_mode = "off"
        self.updates_code = True
        self.updates: list[dict[str, Any]] = []
        self.pictures: dict[str, Picture] = {}
        self._parts: dict[int, bytearray] = {}
        self._picture_locks: dict[str, asyncio.Lock] = {}
        self.remote_time: Any = None
        self.mirror = Mirror(hass, entry)

    async def serve(
        self, channel: SecureChannel, hello: dict[str, Any], source: str | None
    ) -> None:
        """Handle an authenticated connection until it ends."""
        if hello["type"] == "leaving":
            self._issue("site_left")
            return
        if hello["type"] == "test":
            # A separate connection, so that testing never disturbs the real one.
            await channel.send("tested", time=time.time())
            return
        self._check_duplicate(str(hello.get("boot"))[:32])

        # The site has proven its identity, so the newest connection wins. The old
        # one is usually a leftover that has not timed out yet.
        previous, self._channel = self._channel, channel
        if previous:
            self.set_offline()
            await previous.close()
        try:
            await channel.send("welcome", version=PROTOCOL_VERSION, time=time.time())
            self.source = source
            self.can_manage = False
            self.can_restart = "off"
            self.restarting = False
            self.updates_mode = "off"
            self.updates = []
            self.mirror.start()
            self._pause_until = None
            ir.async_delete_issue(self.hass, DOMAIN, f"site_left_{self.entry.entry_id}")
            self.set_online()
            while True:
                async with asyncio.timeout(SERVER_TIMEOUT):
                    message = await channel.receive()
                self.touch()
                match message["type"]:
                    case "ping":
                        await channel.send("pong", time=time.time())
                        self.notify()
                    case "latency":
                        value = message.get("value")
                        self.latency = value if type(value) is int else None
                    case "pausing":
                        self._pause_until = parse_pause(message.get("until"))
                    case "updates":
                        self._read_updates(message)
                    case "features":
                        self.can_manage = message.get("manage") is True
                        self.can_test = message.get("test") is True
                        self.saving = message.get("saving") is True
                        restart = message.get("restart")
                        self.can_restart = (
                            restart if restart in ("core", "host") else "off"
                        )
                        self.restart_code = message.get("restart_code") is not False
                        self.notify()
                    case "catalog":
                        self._add_to_catalog(message)
                    case "snapshot":
                        self.mirror.handle_snapshot(message)
                        self._forget_pictures()
                    case "state":
                        self.mirror.handle_state(message.get("item"))
                    case "picture":
                        self._add_part(message)
                    case "result":
                        self.remote_time = message.get("time")
                        result = self._results.get(message.get("id"))
                        if result and not result.done():
                            result.set_result(message.get("error"))
        except (ChannelError, TimeoutError):
            pass
        finally:
            if self._channel is channel:
                self._channel = None
                self.set_offline()

    @callback
    def set_offline(self) -> None:
        """Mark as disconnected, and say if that was planned."""
        if self._pause_until:
            self.status, self.next_attempt = Status.PAUSED, self._pause_until
        else:
            self.status, self.next_attempt = Status.OFFLINE, None
        super().set_offline()

    async def async_reconnect(self) -> None:
        """Drop the connection. The remote site then makes a new one."""
        if not self._channel:
            raise self._command_error("cannot_dial")
        await self._channel.close()

    async def async_command(
        self, entity_id: str, service: str, data: dict[str, Any]
    ) -> None:
        """Ask the remote site to do something, now or not at all."""
        error = await self._request(
            next(self._command_ids),
            COMMAND_TIMEOUT,
            "command",
            entity=entity_id,
            service=service,
            data=data,
            time=time.time(),
        )
        if error in ("offline", "no_answer"):
            raise self._command_error(error)
        if error:
            known = ("not_allowed", "too_old", "unavailable")
            raise self._command_error(error if error in known else "failed")

    async def _request(
        self, request_id: int, timeout: float, kind: str, **data: Any
    ) -> str | None:
        """Send a request, and return why it failed, or None."""
        if not self.online or not self._channel:
            return "offline"
        result = self._results[request_id] = asyncio.get_running_loop().create_future()
        try:
            async with asyncio.timeout(timeout):
                await self._channel.send(kind, id=request_id, **data)
                return await result
        except (ChannelError, TimeoutError):
            return "no_answer"
        finally:
            del self._results[request_id]

    async def async_ping(self) -> str | None:
        """Ask for an answer now. Returns why there was none, or None."""
        channel = self._channel
        error = await self._request(next(self._command_ids), COMMAND_TIMEOUT, "test")
        if error == "no_answer" and channel:
            # No need to wait for the heartbeat. The remote site connects again.
            await channel.close()
        return error

    async def async_picture(self, entity_id: str, new: bool = False) -> str | None:
        """Make sure there is a picture. Returns why there is no newer one, or None."""
        asked = dt_util.utcnow()
        lock = self._picture_locks.setdefault(entity_id, asyncio.Lock())
        async with lock:
            if known := self.pictures.get(entity_id):
                age = (asked - known.taken).total_seconds()
                # Below zero: it arrived while this request was waiting.
                if age < 0 or (
                    not new and age < (SAVING_AGE if self.saving else PICTURE_AGE)
                ):
                    return None
            request_id = next(self._command_ids)
            parts = self._parts[request_id] = bytearray()
            try:
                error = await self._request(
                    request_id, PICTURE_TIMEOUT, "take_picture", entity=entity_id
                )
            finally:
                del self._parts[request_id]
            if error:
                return error if error in _PICTURE_ERRORS else "no_picture"
            # Only a JPEG is ever passed on to a browser.
            if not parts.startswith(b"\xff\xd8\xff"):
                return "no_picture"
            if entity_id not in self.mirror.entities:
                return "not_allowed"
            self.pictures[entity_id] = Picture(bytes(parts), dt_util.utcnow())
            self.mirror.notify(entity_id)
            return None

    @callback
    def _add_part(self, message: dict[str, Any]) -> None:
        """Collect part of a picture that this site asked for."""
        parts, data = self._parts.get(message.get("id")), message.get("data")
        if parts is None or not isinstance(data, str):
            return
        try:
            part = b64decode(data, validate=True)
        except ValueError:
            return
        if len(parts) + len(part) <= MAX_PICTURE:
            parts.extend(part)

    @callback
    def _forget_pictures(self) -> None:
        """Delete the pictures of cameras that are no longer shared."""
        if self.mirror.complete:
            for entity_id in self.pictures.keys() - self.mirror.entities.keys():
                del self.pictures[entity_id]

    @callback
    def _read_updates(self, message: dict[str, Any]) -> None:
        """Keep what the remote site says it can update, checked and trimmed."""
        mode = message.get("mode")
        self.updates_mode = mode if mode in ("show", "install") else "off"
        self.updates_code = message.get("code") is not False
        items = message.get("items")
        found: list[dict[str, Any]] = []

        def text(value: Any, size: int) -> str | None:
            return value[:size] if isinstance(value, str) else None

        for item in items if isinstance(items, list) else []:
            key = item.get("key") if isinstance(item, dict) else None
            if not (
                isinstance(key, str) and key.startswith("update.") and len(key) < 256
            ):
                continue
            url = text(item.get("url"), 500)
            percent = item.get("percent")
            found.append(
                {
                    "key": key,
                    "title": text(item.get("title"), 100) or key,
                    "installed": text(item.get("installed"), 64),
                    "latest": text(item.get("latest"), 64),
                    "url": url if url and url.startswith("https://") else None,
                    "summary": text(item.get("summary"), 600) or "",
                    "progress": item.get("progress") is True,
                    "percent": percent
                    if type(percent) in (int, float) and 0 <= percent <= 100
                    else None,
                    "backup": item.get("backup") is True,
                    "install": item.get("install") is True,
                }
            )
            if len(found) >= 100:
                break
        self.updates = found if self.updates_mode != "off" else []
        self.notify()

    async def async_check_updates(self) -> None:
        """Ask the remote site to look for updates now."""
        if self.updates_mode == "off":
            raise ManageError("updates_off")
        await self._manage(next(self._command_ids), "check_updates")

    async def async_install_update(
        self, key: str, backup: bool, code: str = ""
    ) -> None:
        """Ask the remote site to install one of the updates it listed."""
        if self.updates_mode != "install":
            raise ManageError("updates_off")
        if not any(item["key"] == key for item in self.updates):
            raise ManageError("no_update")
        await self._manage(
            next(self._command_ids), "install_update", key=key, backup=backup, code=code
        )

    async def async_restart(self, target: str, code: str = "") -> None:
        """Ask the remote site to restart Home Assistant or the computer."""
        if self.can_restart == "off" or (
            target == "host" and self.can_restart != "host"
        ):
            raise ManageError("restart_off")
        await self._manage(next(self._command_ids), "restart", target=target, code=code)
        self.restarting = True
        self.notify()

    async def async_manage(self, kind: str, **data: Any) -> None:
        """Ask the remote site to change what it shares."""
        await self._manage(next(self._command_ids), kind, **data)

    async def async_manage_open(self, code: str) -> list[dict[str, str]]:
        """Ask for everything that can be shared, with a code checked there."""
        request_id = next(self._command_ids)
        self._catalogs[request_id] = []
        try:
            await self._manage(request_id, "manage_open", code=code)
            return self._catalogs[request_id]
        finally:
            del self._catalogs[request_id]

    async def _manage(self, request_id: int, kind: str, **data: Any) -> None:
        if error := await self._request(request_id, MANAGE_TIMEOUT, kind, **data):
            raise ManageError(error if isinstance(error, str) else "failed")

    @callback
    def _add_to_catalog(self, message: dict[str, Any]) -> None:
        """Collect part of a list that this site asked for."""
        found = self._catalogs.get(message.get("id"))
        items = message.get("items")
        if found is None or not isinstance(items, list):
            return
        for item in items:
            match item:
                case {
                    "id": str(id_),
                    "name": str(name),
                    "area": str(area),
                    "level": "" | "show" | "control" as level,
                } if len(found) < MAX_CATALOG and len(id_) <= 255:
                    found.append(
                        {
                            "id": id_,
                            "name": name[:80],
                            "area": area[:40],
                            "level": level,
                        }
                    )

    def _command_error(self, key: str) -> HomeAssistantError:
        return HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key=key,
            translation_placeholders={"name": self.entry.title},
        )

    @callback
    def _check_duplicate(self, boot: str) -> None:
        """Warn when two running copies of a site take turns connecting."""
        if boot == self._boot:
            return
        if boot in self._old_boots:
            self._issue("duplicate_site")
        if self._boot:
            self._old_boots.add(self._boot)
        self._boot = boot

    @callback
    def _issue(self, key: str) -> None:
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            f"{key}_{self.entry.entry_id}",
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=key,
            translation_placeholders={"name": self.entry.title},
        )

    async def disconnect(self) -> None:
        """Close the connection, for example when the entry is unloaded."""
        if self._channel:
            await self._channel.close()


class Hub:
    """Everything that exists once per Home Assistant."""

    def __init__(self, hass: HomeAssistant, private: bytes) -> None:
        """Initialize."""
        self.hass = hass
        self.private = private
        self.public = public_key(private)
        self.window: PairingWindow | None = None
        self.sites: dict[str, Site] = {}
        self.pending: dict[str, float] = {}
        self.accepting = False  # True once this is the main site of something
        self.handshakes = 0
        self.checker = CodeChecker(hass)
        self.seen: dict[str, float] = {}
        self.packages: dict[str, dict[str, Any]] = {}
        self._downloads: dict[str, tuple[float, str, bytes, str]] = {}
        self._package_store: Store[dict[str, dict[str, Any]]] = Store(
            hass, 1, f"{DOMAIN}.packages", private=True
        )
        self._seen_store: Store[dict[str, float]] = Store(hass, 1, f"{DOMAIN}.seen")

    async def async_load(self) -> None:
        """Load when each site was last seen."""
        self.seen = await self._seen_store.async_load() or {}
        self.packages = await self._package_store.async_load() or {}
        self._prune_packages()

    # ---- Packages: pairing with a file instead of being at both sites ----

    def _prune_packages(self) -> None:
        now = time.time()
        for package_id in [i for i, p in self.packages.items() if p["expires"] < now]:
            del self.packages[package_id]
            self._save_packages()

    def _save_packages(self) -> None:
        self._package_store.async_delay_save(lambda: self.packages, 1)

    @property
    def is_open(self) -> bool:
        """Return if anything may connect: a paired site, or one with a package."""
        self._prune_packages()
        return self.accepting or bool(self.packages)

    def make_package(
        self, url: str, approver: str, approver_name: str, days: int
    ) -> tuple[str, dict[str, Any]]:
        """Make a package, and return a download link and its content.

        The file holds nothing that works alone. The main site keeps the rest,
        and pairing also needs a code from the approver's authenticator app.
        """
        package_id = secrets.token_hex(16)
        expires = time.time() + days * 86400
        self.packages[package_id] = {
            "approver": approver,
            "expires": expires,
            "made": time.time(),
            "attempts": 0,
        }
        self._save_packages()
        content = {
            "format": PACKAGE_FORMAT,
            "version": PROTOCOL_VERSION,
            "main": self.hass.config.location_name,
            "url": url,
            "key": self.public,
            "package": package_id,
            "approver": approver_name,
            "expires": dt_util.utc_from_timestamp(expires).isoformat(),
        }
        token = secrets.token_urlsafe(24)
        now = time.monotonic()
        self._downloads = {t: d for t, d in self._downloads.items() if d[0] > now}
        name = f"remote-site-{slugify(self.hass.config.location_name) or 'main'}.rsm"
        data = json.dumps(content, indent=2).encode()
        self._downloads[token] = (now + DOWNLOAD_TIME, name, data, "application/json")
        # Instructions to keep with the file, in the main site's language.
        guide = connection_guide(
            main=self.hass.config.location_name,
            url=url,
            file=name,
            approver=approver_name,
            expires=dt_util.as_local(dt_util.utc_from_timestamp(expires)),
            language=self.hass.config.language,
        )
        guide_token = secrets.token_urlsafe(24)
        self._downloads[guide_token] = (
            now + DOWNLOAD_TIME,
            GUIDE_FILE,
            guide.encode(),
            "text/markdown; charset=utf-8",
        )
        return f"{PATH_PACKAGE}/{token}", {
            **content,
            "file": name,
            "guide": f"{PATH_PACKAGE}/{guide_token}",
        }

    def download(self, token: str) -> tuple[str, bytes, str] | None:
        """Return a package file, or its instructions, while the link works."""
        found = self._downloads.get(token)
        if not found or found[0] < time.monotonic():
            return None
        return found[1], found[2], found[3]

    @callback
    def withdraw_packages(self) -> int:
        """Make every package unusable."""
        count = len(self.packages)
        self.packages.clear()
        self._downloads.clear()
        self._save_packages()
        return count

    async def handle_package(
        self, channel: SecureChannel, hello: dict[str, Any]
    ) -> None:
        """Pair a site that brings a package and a code."""
        self._prune_packages()
        package_id = str(hello.get("package"))[:64]
        if not (package := self.packages.get(package_id)):
            await channel.send("refused", reason="used")
            return
        error = await self.checker.async_check(package["approver"], hello.get("code"))
        name = clean_name(hello.get("name"))
        if error:
            package["attempts"] += 1
            if package["attempts"] >= MAX_CODE_ATTEMPTS:
                del self.packages[package_id]
            self._save_packages()
            self._notify(
                f"A package was used with a wrong code, by a site called **{name}**."
            )
            await channel.send("refused", reason=error)
            return
        # One package, one site.
        del self.packages[package_id]
        self._save_packages()
        key = channel.peer_key
        self.pending[key] = time.monotonic() + PENDING_GRACE
        await channel.send("paired", name=self.hass.config.location_name)
        try:
            async with asyncio.timeout(HANDSHAKE_TIMEOUT):
                answer = await channel.receive()
        except (ChannelError, TimeoutError):
            self.pending.pop(key, None)
            raise
        if answer["type"] != "ack":
            return
        await self.hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "package"}, data={"key": key, "name": name}
        )

    @callback
    def _notify(self, text: str) -> None:
        now = dt_util.now().strftime("%Y-%m-%d %H:%M")
        persistent_notification.async_create(self.hass, f"{now}: {text}", title=NAME)

    @callback
    def follow_seen(self, entry_id: str, link: LinkState) -> None:
        """Restore when a site was last seen, and save it from now on."""
        if seen := self.seen.get(entry_id):
            link.last_contact = dt_util.utc_from_timestamp(seen)

        @callback
        def save(when: datetime) -> None:
            self.seen[entry_id] = when.timestamp()
            self._seen_store.async_delay_save(lambda: self.seen, 5)

        link.save_seen = save

    @callback
    def forget_seen(self, entry_id: str) -> None:
        """Forget a site that was removed."""
        if self.seen.pop(entry_id, None):
            self._seen_store.async_delay_save(lambda: self.seen, 5)

    @callback
    def open_window(self) -> PairingWindow:
        """Open a new pairing window. There is never more than one."""
        if self.window:
            self.window.close()
        self.window = PairingWindow()
        return self.window

    @callback
    def close_window(self, window: PairingWindow) -> None:
        """Close a window."""
        window.close()
        if self.window is window:
            self.window = None

    async def approve(self, session: PairSession) -> bool:
        """Approve a waiting site. Returns False if it is no longer there."""
        if session.decision.done():
            return False
        # It may connect before its config entry exists here.
        key = session.channel.peer_key
        self.pending[key] = time.monotonic() + PENDING_GRACE
        session.decision.set_result(True)
        if not (paired := await session.result):
            self.pending.pop(key, None)
        return paired

    def is_known(self, key: str) -> bool:
        """Return if a key is paired, also when its entry is not loaded."""
        if self.pending.get(key, 0) > time.monotonic():
            return True
        self.pending.pop(key, None)
        return any(
            entry.data[CONF_ROLE] == ROLE_MAIN and entry.data[CONF_PEER_KEY] == key
            for entry in self.hass.config_entries.async_entries(DOMAIN)
        )

    async def handle_pair(
        self, ws: web.WebSocketResponse, window: PairingWindow
    ) -> None:
        """Show a code on a new site and wait for the admin's decision."""
        channel = await handshake(
            ws, private=self.private, initiator=False, pairing=True
        )
        async with asyncio.timeout(HANDSHAKE_TIMEOUT):
            hello = await channel.receive()
        if hello["type"] != "pair" or not window.is_open:
            return
        session = PairSession(channel, clean_name(hello.get("name")), window.new_code())
        window.sessions.append(session)
        reply: asyncio.Task[dict[str, Any]] | None = None
        paired = False
        try:
            await channel.send(
                "code", code=session.code, name=self.hass.config.location_name
            )
            # Also notices when the remote site gives up while waiting.
            reply = asyncio.create_task(channel.receive())
            await asyncio.wait(
                {reply, session.decision},
                timeout=window.remaining,
                return_when=asyncio.FIRST_COMPLETED,
            )
            if reply.done():
                return
            if not session.decision.done() or not session.decision.result():
                await channel.send("rejected")
                return
            await channel.send("paired")
            async with asyncio.timeout(HANDSHAKE_TIMEOUT):
                paired = (await reply)["type"] == "ack"
        finally:
            window.sessions.remove(session)
            if not session.decision.done():
                session.decision.set_result(False)
            session.result.set_result(paired)
            if reply:
                reply.cancel()
                await asyncio.gather(reply, return_exceptions=True)

    async def handle_connect(
        self, ws: web.WebSocketResponse, source: str | None
    ) -> None:
        """Authenticate a site that says it is already paired."""
        self.handshakes += 1
        try:
            channel = await handshake(
                ws, private=self.private, initiator=False, pairing=False
            )
            # The first message proves this is not a replayed handshake.
            async with asyncio.timeout(HANDSHAKE_TIMEOUT):
                hello = await channel.receive()
        finally:
            self.handshakes -= 1

        if hello["type"] == "package_pair":
            await self.handle_package(channel, hello)
        elif site := self.sites.get(channel.peer_key):
            await site.serve(channel, hello, source)
        elif self.is_known(channel.peer_key):
            await channel.send("retry")
        else:
            # Only sites that were paired once know our key and get this far.
            await channel.send("revoked")


class _SocketView(HomeAssistantView):
    requires_auth = False  # the Noise handshake authenticates instead
    cors_allowed = False

    async def _upgrade(self, request: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse(max_msg_size=MAX_MESSAGE, compress=False)
        await ws.prepare(request)
        return ws


def _not_found() -> web.Response:
    return web.Response(status=HTTPStatus.NOT_FOUND)


class PairView(_SocketView):
    """Answers only while a pairing window is open."""

    url = PATH_PAIR
    name = "api:site_link:pair"

    async def get(self, request: web.Request) -> web.StreamResponse:
        """Handle a site that wants to pair."""
        hub = request.app[KEY_HASS].data[DATA_HUB]
        window = hub.window
        if not window or not window.is_open or window.connecting >= MAX_PAIR_SESSIONS:
            return _not_found()
        window.connecting += 1
        try:
            ws = await self._upgrade(request)
            try:
                await hub.handle_pair(ws, window)
            except (ChannelError, TimeoutError) as err:
                _LOGGER.debug("Pairing connection ended: %s", err)
            finally:
                await ws.close()
        finally:
            window.connecting -= 1
        return ws


class ConnectView(_SocketView):
    """Where paired sites connect."""

    url = PATH_CONNECT
    name = "api:site_link:connect"

    async def get(self, request: web.Request) -> web.StreamResponse:
        """Handle a paired site."""
        hub = request.app[KEY_HASS].data[DATA_HUB]
        if not hub.is_open or hub.handshakes >= MAX_HANDSHAKES:
            return _not_found()
        ws = await self._upgrade(request)
        try:
            await hub.handle_connect(ws, request.remote)
        except (ChannelError, TimeoutError) as err:
            _LOGGER.debug("Connection refused: %s", err)
        finally:
            await ws.close()
        return ws


class PackageView(HomeAssistantView):
    """Download a package or its instructions. The link is random, works two hours."""

    url = PATH_PACKAGE + "/{token}"
    name = "api:site_link:package"
    requires_auth = False

    async def get(self, request: web.Request, token: str) -> web.StreamResponse:
        """Send the file."""
        hub = request.app[KEY_HASS].data[DATA_HUB]
        if not (found := hub.download(token)):
            return _not_found()
        name, data, kind = found
        return web.Response(
            body=data,
            content_type=kind.split(";")[0],
            charset="utf-8" if "charset" in kind else None,
            headers={
                "Content-Disposition": f'attachment; filename="{name}"',
                "Cache-Control": "no-store",
            },
        )


@singleton(DATA_HUB, async_=True)
async def async_get_hub(hass: HomeAssistant) -> Hub:
    """Return the hub, creating the identity key on first use."""
    store: Store[dict[str, str]] = Store(
        hass, 1, f"{DOMAIN}.identity", private=True, atomic_writes=True
    )
    if not (data := await store.async_load()):
        data = {"private_key": new_private_key().hex()}
        await store.async_save(data)
    hub = Hub(hass, bytes.fromhex(data["private_key"]))
    await hub.async_load()
    hass.http.register_view(PairView())
    hass.http.register_view(ConnectView())
    hass.http.register_view(PackageView())
    return hub
