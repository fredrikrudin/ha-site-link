"""The pairing wizard, for both sites."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
import json
from typing import Any

import voluptuous as vol

from homeassistant.components import persistent_notification
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_CODE, CONF_ICON, CONF_NAME, CONF_URL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.hassio import is_hassio
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    FileSelector,
    FileSelectorConfig,
    IconSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    QrCodeSelector,
    QrCodeSelectorConfig,
    QrErrorCorrectionLevel,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    StateSelector,
    StateSelectorConfig,
)
from homeassistant.util import dt as dt_util

from .channel import ChannelError
from .check import own_url
from .client import (
    ConnectError,
    InvalidUrl,
    Revoked,
    async_say_goodbye,
    normalize_url,
    open_channel,
    say_hello,
)
from .const import (
    CONF_APPROVER,
    CONF_CONTROL,
    CONF_PEER_KEY,
    CONF_RESTART,
    CONF_ROLE,
    CONF_SAVE_DATA_ENTITY,
    CONF_SAVE_DATA_STATE,
    CONF_SHARE,
    CONF_UPDATES,
    CONF_UPDATES_CODE,
    CONTROL_DOMAINS,
    DEFAULT_ICON,
    DOMAIN,
    DOWNLOAD_TIME,
    GUIDE_FILE,
    HANDSHAKE_TIMEOUT,
    MAX_PACKAGE_DAYS,
    NAME,
    PACKAGE_DAYS,
    PACKAGE_FORMAT,
    PAIRING_WINDOW,
    PROTOCOL_VERSION,
    ROLE_MAIN,
    ROLE_REMOTE,
    SHARE_DOMAINS,
)
from .hub import Hub, PairingWindow, PairSession, async_get_hub, clean_name
from .mfa import async_approvers
from .share import clean_options

OFF = "off"


class InvalidPackage(Exception):
    """The file is not a usable package. The text is a translation key."""


def _read_upload(hass: HomeAssistant, file_id: str) -> bytes:
    """Read an uploaded file. Runs in the executor."""
    try:
        with process_uploaded_file(hass, file_id) as path:
            if path.stat().st_size > 10_000:
                raise InvalidPackage("not_a_package")
            return path.read_bytes()
    except (OSError, ValueError) as err:
        raise InvalidPackage("not_a_package") from err


def read_package(raw: bytes) -> dict[str, Any]:
    """Check a package file, and return what is needed from it."""
    try:
        data = json.loads(raw)
    except ValueError as err:
        raise InvalidPackage("not_a_package") from err
    if not isinstance(data, dict) or data.get("format") != PACKAGE_FORMAT:
        raise InvalidPackage("not_a_package")
    if data.get("version") != PROTOCOL_VERSION:
        raise InvalidPackage("package_version")
    try:
        key, package_id = str(data["key"]), str(data["package"])
        bytes.fromhex(key)
        if len(key) != 64 or not (16 <= len(package_id) <= 64):
            raise ValueError
        url = normalize_url(str(data["url"]))
        expires = dt_util.parse_datetime(str(data["expires"]))
    except (KeyError, ValueError, InvalidUrl) as err:
        raise InvalidPackage("not_a_package") from err
    if not expires or expires < dt_util.utcnow():
        raise InvalidPackage("package_expired")
    return {
        "key": key,
        "package": package_id,
        "url": url,
        "main": str(data.get("main", ""))[:40],
    }


def share_schema(hass: HomeAssistant, options: Mapping[str, Any]) -> vol.Schema:
    """Form for what is shared, and what may be controlled."""
    own = [
        entry.entity_id
        for entry in er.async_get(hass).entities.values()
        if entry.platform == DOMAIN
    ]

    def field(key: str, domains: tuple[str, ...]) -> dict[vol.Optional, EntitySelector]:
        selector = EntitySelector(
            EntitySelectorConfig(
                domain=list(domains), multiple=True, exclude_entities=own
            )
        )
        return {vol.Optional(key, default=list(options.get(key, []))): selector}

    return vol.Schema(
        {**field(CONF_SHARE, SHARE_DOMAINS), **field(CONF_CONTROL, CONTROL_DOMAINS)}
    )


def icon_schema(options: Mapping[str, Any]) -> vol.Schema:
    """Form for the icon of a remote site."""
    icon = options.get(CONF_ICON, DEFAULT_ICON)
    return vol.Schema({vol.Required(CONF_ICON, default=icon): IconSelector()})


class SiteOptionsFlow(OptionsFlow):
    """Change how the main site shows a remote site."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Start with the only step."""
        return await self.async_step_site()

    async def async_step_site(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the form."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="site",
            data_schema=icon_schema(self.config_entry.options),
            description_placeholders={"name": self.config_entry.title},
        )


async def approver_form(
    hass: HomeAssistant, current: str | None, user_input: dict[str, Any] | None
) -> tuple[str | None, vol.Schema, dict[str, str]]:
    """Check who may approve changes from the main site.

    Returns the chosen user, and the form with any errors.
    """
    approvers = await async_approvers(hass)
    errors: dict[str, str] = {}
    chosen = (user_input or {}).get(CONF_APPROVER) or current or OFF
    if chosen not in approvers:
        chosen = OFF
    if user_input is not None and chosen != OFF and chosen != current:
        # Shows that the app and this site's clock agree, while someone is here.
        checker = (await async_get_hub(hass)).checker
        if error := await checker.async_check(chosen, user_input.get(CONF_CODE, "")):
            errors[CONF_CODE] = "wrong_app_code" if error == "wrong_code" else error
    options = [SelectOptionDict(value=OFF, label=OFF)] + [
        SelectOptionDict(value=user_id, label=name)
        for user_id, name in approvers.items()
    ]
    schema: dict[Any, Any] = {
        vol.Required(CONF_APPROVER, default=chosen): SelectSelector(
            SelectSelectorConfig(
                options=options,
                mode=SelectSelectorMode.LIST,
                translation_key=CONF_APPROVER,
            )
        )
    }
    if approvers:
        schema[vol.Optional(CONF_CODE)] = str
    return None if chosen == OFF else chosen, vol.Schema(schema), errors


class ShareOptionsFlow(OptionsFlow):
    """Change what this remote site shares, and who may approve changes."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose what to change."""
        return self.async_show_menu(
            step_id="init",
            menu_options=["share", "approver", "save_data", "restart", "updates"],
            description_placeholders={"name": self.config_entry.title},
        )

    async def async_step_share(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change what is shared."""
        options = self.config_entry.options
        if user_input is not None:
            chosen = clean_options(
                self.hass,
                user_input.get(CONF_SHARE, []),
                user_input.get(CONF_CONTROL, []),
            )
            return self.async_create_entry(data={**options, **chosen})
        return self.async_show_form(
            step_id="share",
            data_schema=share_schema(self.hass, options),
            description_placeholders={"name": self.config_entry.title},
        )

    async def async_step_approver(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change who may approve changes from the main site."""
        options = self.config_entry.options
        chosen, schema, errors = await approver_form(
            self.hass, options.get(CONF_APPROVER), user_input
        )
        if user_input is not None and not errors:
            return self.async_create_entry(data={**options, CONF_APPROVER: chosen})
        return self.async_show_form(
            step_id="approver",
            data_schema=schema,
            errors=errors,
            description_placeholders={"name": self.config_entry.title},
        )

    _saver_entity: str = ""

    async def async_step_save_data(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose what turns Save data on, such as a lock or a garage door."""
        options = self.config_entry.options
        if user_input is not None:
            entity = user_input.get(CONF_SAVE_DATA_ENTITY)
            if not entity:
                cleared = {
                    k: v
                    for k, v in options.items()
                    if k not in (CONF_SAVE_DATA_ENTITY, CONF_SAVE_DATA_STATE)
                }
                return self.async_create_entry(data=cleared)
            self._saver_entity = entity
            return await self.async_step_save_data_state()
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SAVE_DATA_ENTITY,
                    description={"suggested_value": options.get(CONF_SAVE_DATA_ENTITY)},
                ): EntitySelector(EntitySelectorConfig())
            }
        )
        return self.async_show_form(
            step_id="save_data",
            data_schema=schema,
            description_placeholders={"name": self.config_entry.title},
        )

    async def async_step_restart(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose if the main site may restart this site."""
        options = self.config_entry.options
        if user_input is not None:
            return self.async_create_entry(
                data={**options, CONF_RESTART: user_input[CONF_RESTART]}
            )
        choices = ["off", "core", *(["host"] if is_hassio(self.hass) else [])]
        current = options.get(CONF_RESTART, "off")
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_RESTART, default=current if current in choices else "core"
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=choices,
                        translation_key=CONF_RESTART,
                        mode=SelectSelectorMode.LIST,
                    )
                )
            }
        )
        approver = options.get(CONF_APPROVER)
        user = await self.hass.auth.async_get_user(approver) if approver else None
        return self.async_show_form(
            step_id="restart" if user else "restart_no_code",
            data_schema=schema,
            description_placeholders={
                "name": self.config_entry.title,
                "approver": (user.name or "") if user else "",
            },
        )

    async def async_step_updates(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose if the main site may see and install updates here."""
        options = self.config_entry.options
        approver = options.get(CONF_APPROVER)
        errors: dict[str, str] = {}
        if user_input is not None:
            wants_code = user_input.get(CONF_UPDATES_CODE, False)
            if user_input[CONF_UPDATES] == "install" and wants_code and not approver:
                errors[CONF_UPDATES_CODE] = "needs_approver"
            else:
                return self.async_create_entry(
                    data={
                        **options,
                        CONF_UPDATES: user_input[CONF_UPDATES],
                        CONF_UPDATES_CODE: wants_code,
                    }
                )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_UPDATES, default=options.get(CONF_UPDATES, "off")
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=["off", "show", "install"],
                        translation_key=CONF_UPDATES,
                        mode=SelectSelectorMode.LIST,
                    )
                ),
                vol.Required(
                    CONF_UPDATES_CODE,
                    default=options.get(CONF_UPDATES_CODE, bool(approver)),
                ): bool,
            }
        )
        user = await self.hass.auth.async_get_user(approver) if approver else None
        return self.async_show_form(
            step_id="updates",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "name": self.config_entry.title,
                "approver": (user.name or "") if user else "",
            },
        )

    async def async_step_restart_no_code(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The same choice, when no code is needed."""
        return await self.async_step_restart(user_input)

    async def async_step_save_data_state(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the state in which data is saved."""
        options = self.config_entry.options
        entity = self._saver_entity
        if user_input is not None:
            return self.async_create_entry(
                data={
                    **options,
                    CONF_SAVE_DATA_ENTITY: entity,
                    CONF_SAVE_DATA_STATE: str(user_input[CONF_SAVE_DATA_STATE]),
                }
            )
        same = options.get(CONF_SAVE_DATA_ENTITY) == entity
        state = self.hass.states.get(entity)
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SAVE_DATA_STATE,
                    default=options.get(CONF_SAVE_DATA_STATE)
                    if same
                    else vol.UNDEFINED,
                ): StateSelector(StateSelectorConfig(entity_id=entity))
            }
        )
        return self.async_show_form(
            step_id="save_data_state",
            data_schema=schema,
            description_placeholders={
                "name": self.config_entry.title,
                "entity": state.name if state else entity,
            },
        )


class SiteLinkConfigFlow(ConfigFlow, domain=DOMAIN):
    """Pair this Home Assistant with another one."""

    VERSION = 1

    _hub: Hub
    # Main site
    _window: PairingWindow | None = None
    _session: PairSession | None = None
    # Remote site
    _url: str
    _site_name: str
    _pairing: asyncio.Task[None] | None = None
    _code: asyncio.Future[str] | None = None
    _main_name = ""
    _main_key = ""
    _error: str | None = None
    _unsaved: dict[str, Any] | None = None
    _options: dict[str, Any]
    _package: tuple[str, dict[str, Any]]
    _imported: dict[str, Any] | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the settings. Only the remote site decides what is shared."""
        if config_entry.data[CONF_ROLE] == ROLE_REMOTE:
            return ShareOptionsFlow()
        return SiteOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose what this Home Assistant is."""
        self._hub = await async_get_hub(self.hass)
        options = ["main", "main_package", "remote", "remote_package"]
        if self._hub.packages:
            options.append("withdraw")
        return self.async_show_menu(step_id="user", menu_options=options)

    # ---- Package: pair with a file ----

    async def async_step_main_package(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Make a package that a remote site can import."""
        approvers = await async_approvers(self.hass)
        if not approvers:
            return self.async_abort(reason="no_approver")
        if not (url := own_url(self.hass)):
            return self.async_abort(reason="no_url")
        errors: dict[str, str] = {}
        if user_input is not None:
            user = user_input[CONF_APPROVER]
            # The person who will approve the import also approves the export.
            if error := await self._hub.checker.async_check(
                user, user_input.get(CONF_CODE, "")
            ):
                errors[CONF_CODE] = "wrong_app_code" if error == "wrong_code" else error
        if user_input is not None and not errors:
            link, content = self._hub.make_package(
                url, user, approvers[user], int(user_input["days"])
            )
            self._package = (link, content)
            return await self.async_step_package_ready()
        options = [SelectOptionDict(value=k, label=v) for k, v in approvers.items()]
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_APPROVER, default=next(iter(approvers))
                ): SelectSelector(
                    SelectSelectorConfig(options=options, mode=SelectSelectorMode.LIST)
                ),
                vol.Required("days", default=PACKAGE_DAYS): NumberSelector(
                    NumberSelectorConfig(
                        min=1, max=MAX_PACKAGE_DAYS, mode=NumberSelectorMode.BOX
                    )
                ),
                vol.Required(CONF_CODE): str,
            }
        )
        return self.async_show_form(
            step_id="main_package",
            data_schema=self.add_suggested_values_to_schema(
                schema, {k: v for k, v in (user_input or {}).items() if k != CONF_CODE}
            ),
            errors=errors,
            description_placeholders={"url": url},
            last_step=False,
        )

    async def async_step_package_ready(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show where to download the package."""
        link, content = self._package
        if user_input is not None:
            return self.async_abort(reason="package_made")
        expires = dt_util.as_local(dt_util.parse_datetime(content["expires"]))
        return self.async_show_form(
            step_id="package_ready",
            description_placeholders={
                # A plain link would be opened inside Home Assistant, not downloaded.
                "link": (
                    f'<a href="{link}" download="{content["file"]}" target="_blank" '
                    f'rel="noopener">{content["file"]}</a>'
                ),
                "guide": (
                    f'<a href="{content["guide"]}" download="{GUIDE_FILE}" '
                    f'target="_blank" rel="noopener">{GUIDE_FILE}</a>'
                ),
                "approver": content["approver"],
                "expires": expires.strftime("%Y-%m-%d %H:%M"),
                "hours": str(DOWNLOAD_TIME // 3600),
            },
        )

    async def async_step_withdraw(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Make every package that was not used unusable."""
        if user_input is not None:
            self._hub.withdraw_packages()
            return self.async_abort(reason="withdrawn")
        return self.async_show_form(
            step_id="withdraw",
            description_placeholders={"count": str(len(self._hub.packages))},
        )

    async def async_step_package(
        self, discovery_info: dict[str, Any]
    ) -> ConfigFlowResult:
        """Save a site that was paired with a package."""
        key, name = discovery_info["key"], discovery_info["name"]
        self._notify(name)
        if entry := await self.async_set_unique_id(f"{ROLE_MAIN}_{key}"):
            self.hass.config_entries.async_update_entry(entry, title=name)
            await self.hass.config_entries.async_reload(entry.entry_id)
            return self.async_abort(reason="paired_again")
        return self.async_create_entry(
            title=name, data={CONF_ROLE: ROLE_MAIN, CONF_PEER_KEY: key}
        )

    async def async_step_remote_package(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Import a package from the main site."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._site_name = clean_name(user_input[CONF_NAME])
            # An uploaded file can only be read once, so keep what was read.
            if self._imported is None:
                try:
                    self._imported = read_package(
                        await self.hass.async_add_executor_job(
                            _read_upload, self.hass, user_input["file"]
                        )
                    )
                except InvalidPackage as err:
                    errors["file"] = str(err)
            if self._imported is not None:
                error = await self._async_import(self._imported, user_input[CONF_CODE])
                if not error:
                    return await self.async_step_finish()
                key = CONF_CODE if error in ("wrong_code", "locked") else "base"
                errors[key] = f"package_{error}"
        fields: dict[Any, Any] = {}
        if self._imported is None:
            fields[vol.Required("file")] = FileSelector(
                FileSelectorConfig(accept=".rsm,.json,application/json")
            )
        fields[vol.Required(CONF_NAME, default=self.hass.config.location_name)] = str
        fields[vol.Required(CONF_CODE)] = str
        return self.async_show_form(
            step_id="remote_package",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(fields), {CONF_NAME: getattr(self, "_site_name", None)}
            ),
            errors=errors,
            description_placeholders={
                "main": self._imported["main"] if self._imported else "",
            },
            last_step=False,
        )

    async def _async_import(self, package: dict[str, Any], code: str) -> str | None:
        """Pair with the main site named in a package. Returns why not, or None."""
        if package["key"] == self._hub.public:
            return "same_site"
        try:
            # The main site's key comes from the file, so only it is accepted.
            async with open_channel(
                self.hass, self._hub, package["url"], package["key"]
            ) as channel:
                await channel.send(
                    "package_pair",
                    package=package["package"],
                    code=code,
                    name=self._site_name,
                    version=PROTOCOL_VERSION,
                )
                async with asyncio.timeout(HANDSHAKE_TIMEOUT * 2):
                    answer = await channel.receive()
                if answer["type"] != "paired":
                    reason = answer.get("reason")
                    known = ("wrong_code", "locked", "manage_off", "used")
                    return reason if reason in known else "unknown"
                await channel.send("ack")
        except ConnectError:
            return "cannot_connect"
        except (ChannelError, TimeoutError):
            return "other_site"
        self._url = package["url"]
        self._main_key = package["key"]
        self._main_name = clean_name(answer.get("name") or package["main"])
        return None

    # ---- Main site ----

    async def async_step_main(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Open the pairing window and show the address."""
        if user_input is not None:
            return await self.async_step_code()
        if not (url := own_url(self.hass)):
            return self.async_abort(reason="no_url")
        if self._window is None:
            self._window = self._hub.open_window()
        return self.async_show_form(
            step_id="main",
            data_schema=vol.Schema(
                {
                    vol.Optional("qr"): QrCodeSelector(
                        QrCodeSelectorConfig(
                            data=url,
                            scale=5,
                            error_correction_level=QrErrorCorrectionLevel.MEDIUM,
                        )
                    )
                }
            ),
            description_placeholders={
                "url": url,
                "minutes": str(PAIRING_WINDOW // 60),
                "integration": NAME,
            },
            last_step=False,
        )

    async def async_step_code(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Enter the code that the remote site shows."""
        assert self._window
        errors: dict[str, str] = {}
        if not self._window.is_open:
            return self.async_abort(reason="window_closed")
        if user_input is not None:
            if session := self._window.check(user_input[CONF_CODE]):
                self._session = session
                return await self.async_step_approve()
            if not self._window.is_open:
                self._hub.close_window(self._window)
                return self.async_abort(reason="too_many_attempts")
            errors[CONF_CODE] = "wrong_code"
        return self.async_show_form(
            step_id="code",
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
            errors=errors,
            description_placeholders={"attempts": str(self._window.attempts)},
            last_step=False,
        )

    async def async_step_approve(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show who wants to connect, and approve it."""
        assert self._session and self._window
        name = self._session.name
        if user_input is None:
            return self.async_show_form(
                step_id="approve",
                data_schema=icon_schema({}),
                description_placeholders={"name": name},
            )
        key = self._session.channel.peer_key
        paired = await self._hub.approve(self._session)
        self._hub.close_window(self._window)
        if not paired:
            return self.async_abort(reason="site_gone")
        self._notify(name)
        # A site that was removed and paired again keeps its entry and history.
        if entry := await self.async_set_unique_id(f"{ROLE_MAIN}_{key}"):
            self.hass.config_entries.async_update_entry(entry, options=user_input)
            return self.async_abort(reason="paired_again")
        return self.async_create_entry(
            title=name,
            data={CONF_ROLE: ROLE_MAIN, CONF_PEER_KEY: key},
            options=user_input,
        )

    # ---- Remote site ----

    async def async_step_remote(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Enter the address of the main site."""
        errors: dict[str, str] = {}
        if self._error:
            errors["base"], self._error = self._error, None
        elif user_input is not None:
            self._site_name = clean_name(user_input[CONF_NAME])
            try:
                self._url = normalize_url(user_input[CONF_URL])
            except InvalidUrl:
                errors[CONF_URL] = "invalid_url"
            else:
                self._code = self.hass.loop.create_future()
                self._pairing = self.hass.async_create_background_task(
                    self._async_pair(self._code), "site_link pairing"
                )
                await asyncio.wait(
                    {self._code, self._pairing}, return_when=asyncio.FIRST_COMPLETED
                )
                if self._code.done():
                    return await self.async_step_wait()
                errors["base"] = self._error or "cannot_connect"
                self._error = None
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=self.hass.config.location_name): str,
                vol.Required(CONF_URL): str,
            }
        )
        return self.async_show_form(
            step_id="remote",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
            last_step=False,
        )

    async def _async_pair(self, code: asyncio.Future[str]) -> None:
        """Keep the pairing connection open until the main site decides."""
        try:
            async with open_channel(self.hass, self._hub, self._url) as channel:
                if channel.peer_key == self._hub.public:
                    self._error = "same_site"
                    return
                await channel.send(
                    "pair", name=self._site_name, version=PROTOCOL_VERSION
                )
                async with asyncio.timeout(HANDSHAKE_TIMEOUT):
                    message = await channel.receive()
                digits = str(message.get("code"))
                if message["type"] != "code" or not (
                    digits.isdecimal() and len(digits) == 6
                ):
                    raise ChannelError("no code")
                self._main_name = clean_name(message.get("name"))
                code.set_result(f"{digits[:3]} {digits[3:]}")
                async with asyncio.timeout(PAIRING_WINDOW + HANDSHAKE_TIMEOUT):
                    answer = await channel.receive()
                if answer["type"] != "paired":
                    self._error = "rejected"
                    return
                self._main_key = channel.peer_key
                await channel.send("ack")
        except (ChannelError, TimeoutError):
            if not self._main_key:
                self._error = "connection_lost" if code.done() else "cannot_connect"

    async def async_step_wait(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the code until the main site has approved."""
        assert self._pairing and self._code
        if not self._pairing.done():
            return self.async_show_progress(
                step_id="wait",
                progress_action="approval",
                description_placeholders={
                    "code": self._code.result(),
                    "name": self._main_name,
                },
                progress_task=self._pairing,
            )
        return self.async_show_progress_done(next_step_id="finish")

    async def async_step_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Save the pairing."""
        if not self._main_key:
            return self.async_abort(reason=self._error or "connection_lost")
        self._notify(self._main_name)
        data = {
            CONF_ROLE: ROLE_REMOTE,
            CONF_PEER_KEY: self._main_key,
            CONF_URL: self._url,
        }
        if entry := await self.async_set_unique_id(f"{ROLE_REMOTE}_{self._main_key}"):
            return self.async_update_reload_and_abort(
                entry, data=data, reason="paired_again"
            )
        self._unsaved = data
        return await self.async_step_share()

    async def async_step_share(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose what the main site may see and control."""
        if user_input is None:
            return self.async_show_form(
                step_id="share",
                data_schema=share_schema(self.hass, {}),
                description_placeholders={"name": self._main_name},
                last_step=False,
            )
        self._options = clean_options(
            self.hass, user_input.get(CONF_SHARE, []), user_input.get(CONF_CONTROL, [])
        )
        return await self.async_step_approver()

    async def async_step_approver(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose if this can be changed from the main site later."""
        chosen, schema, errors = await approver_form(self.hass, None, user_input)
        if user_input is None or errors:
            return self.async_show_form(
                step_id="approver",
                data_schema=schema,
                errors=errors,
                description_placeholders={"name": self._main_name},
            )
        assert self._unsaved
        data, self._unsaved = self._unsaved, None
        return self.async_create_entry(
            title=self._main_name,
            data=data,
            options={**self._options, CONF_APPROVER: chosen},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the main site's address without pairing again."""
        entry = self._get_reconfigure_entry()
        if entry.data[CONF_ROLE] == ROLE_MAIN:
            return self.async_abort(reason="nothing_to_change")
        errors: dict[str, str] = {}
        if user_input is not None:
            hub = await async_get_hub(self.hass)
            try:
                url = normalize_url(user_input[CONF_URL])
                async with open_channel(
                    self.hass, hub, url, entry.data[CONF_PEER_KEY]
                ) as channel:
                    await say_hello(channel)
            except InvalidUrl:
                errors[CONF_URL] = "invalid_url"
            except (ChannelError, Revoked, TimeoutError):
                errors["base"] = "not_the_same_site"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_URL: url}
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_URL): str}), user_input or entry.data
            ),
            errors=errors,
        )

    # ---- Both ----

    @callback
    def _notify(self, name: str) -> None:
        """Make a new pairing visible, in case it was not the owner's doing."""
        now = dt_util.now().strftime("%Y-%m-%d %H:%M")
        persistent_notification.async_create(
            self.hass,
            f"**{name}** was paired with this Home Assistant at {now}. If that was "
            f"not you, remove it under Settings > Devices & services > {NAME}.",
            title=NAME,
        )

    @callback
    def async_remove(self) -> None:
        """Clean up when the wizard is finished or closed."""
        if self._window:
            self._hub.close_window(self._window)
        if self._pairing:
            self._pairing.cancel()
        if self._unsaved:
            # Closed after the main site approved, but before this site saved it.
            self.hass.async_create_background_task(
                async_say_goodbye(self.hass, self._hub, self._unsaved),
                "site_link goodbye",
            )
