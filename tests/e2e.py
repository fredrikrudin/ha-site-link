"""End-to-end test: two real Home Assistant servers pair with each other.

Usage, in an environment with homeassistant installed:
    python tests/e2e.py [--keep]
"""

from __future__ import annotations

import asyncio
import base64
import hmac
import io
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile
import time

import aiohttp
from PIL import Image

REPO = Path(__file__).resolve().parent.parent
CLIENT_ID = "http://e2e.local/"
DEVICES = """
input_boolean: {lamp: {}, plug: {}, pump: {}, door: {}, backup_made: {}}
input_text: {firmware: {initial: "1.0.0"}}
input_number: {lamp: {min: 0, max: 255, initial: 200}}
template:
  - light:
      - name: Porch light
        default_entity_id: light.porch
        state: "{{ is_state('input_boolean.lamp', 'on') }}"
        level: "{{ states('input_number.lamp') | int }}"
        turn_on: {action: input_boolean.turn_on, target: {entity_id: input_boolean.lamp}}
        turn_off: {action: input_boolean.turn_off, target: {entity_id: input_boolean.lamp}}
        set_level:
          - action: input_number.set_value
            target: {entity_id: input_number.lamp}
            data: {value: "{{ brightness }}"}
          - {action: input_boolean.turn_on, target: {entity_id: input_boolean.lamp}}
  - switch:
      - name: Heater plug
        default_entity_id: switch.heater
        state: "{{ is_state('input_boolean.plug', 'on') }}"
        turn_on: {action: input_boolean.turn_on, target: {entity_id: input_boolean.plug}}
        turn_off: {action: input_boolean.turn_off, target: {entity_id: input_boolean.plug}}
      - name: Water pump
        default_entity_id: switch.pump
        state: "{{ is_state('input_boolean.pump', 'on') }}"
        turn_on: {action: input_boolean.turn_on, target: {entity_id: input_boolean.pump}}
        turn_off: {action: input_boolean.turn_off, target: {entity_id: input_boolean.pump}}
  - sensor:
      - name: Indoor temperature
        default_entity_id: sensor.indoor
        unit_of_measurement: "°C"
        device_class: temperature
        state_class: measurement
        state: "8.4"
      - name: Not shared
        default_entity_id: sensor.private
        state: "secret-value"
  - update:
      - name: Pump firmware
        default_entity_id: update.pump_firmware
        title: Pump firmware
        installed_version: "{{ states('input_text.firmware') }}"
        latest_version: "1.1.0"
        release_url: https://example.com/pump/1.1.0
        release_summary: Runs the pump longer in frost.
        backup: true
        install:
          - if: "{{ backup }}"
            then:
              - action: input_boolean.turn_on
                target: {entity_id: input_boolean.backup_made}
          - action: input_text.set_value
            target: {entity_id: input_text.firmware}
            data: {value: "1.1.0"}
      - name: Garage firmware
        default_entity_id: update.garage_firmware
        installed_version: "2.0"
        latest_version: "2.1"
  - lock:
      - name: Front door
        default_entity_id: lock.front_door
        state: "{{ 'locked' if is_state('input_boolean.door', 'on') else 'unlocked' }}"
        lock: {action: input_boolean.turn_on, target: {entity_id: input_boolean.door}}
        unlock: {action: input_boolean.turn_off, target: {entity_id: input_boolean.door}}
  - binary_sensor:
      - name: Water leak
        default_entity_id: binary_sensor.leak
        device_class: moisture
        state: "{{ is_state('input_boolean.pump', 'on') }}"
"""
SHARE = {
    "share": ["sensor.indoor", "binary_sensor.leak", "switch.pump"],
    "control": ["light.porch", "switch.heater"],
}


class Server:
    """One Home Assistant process."""

    def __init__(self, base: Path, name: str, port: int) -> None:
        self.name, self.port = name, port
        self.url = f"http://127.0.0.1:{port}"
        self.dir = base / name
        self.proc: asyncio.subprocess.Process | None = None
        self.token = ""
        self.dir.mkdir(parents=True)
        (self.dir / "custom_components").symlink_to(REPO / "custom_components")
        (self.dir / "configuration.yaml").write_text(
            f"homeassistant:\n  name: {name}\n  internal_url: {self.url}\n"
            f"http:\n  server_port: {port}\n"
            "config:\nfrontend:\nhistory:\nlogbook:\nonboarding:\npersistent_notification:\n"
            "logger:\n  default: warning\n  logs:\n    custom_components.site_link: debug\n"
            + (DEVICES if name == "Cabin" else "")
        )

    async def start(self) -> None:
        log = (self.dir / "e2e.log").open("a")
        self.proc = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "homeassistant", "-c", str(self.dir),
            stdout=log, stderr=log,
        )  # fmt: skip
        for _ in range(240):
            await asyncio.sleep(0.5)
            try:
                async with self.http.get(f"{self.url}/api/onboarding") as r:
                    if r.status == 200 or self.token:
                        break
            except aiohttp.ClientError:
                pass
        else:
            raise RuntimeError(f"{self.name} did not start")
        if not self.token:
            await self.onboard()

    async def stop(self, kill: bool = False) -> None:
        if self.proc and self.proc.returncode is None:
            self.proc.kill() if kill else self.proc.terminate()
            await self.proc.wait()

    async def onboard(self) -> None:
        async with self.http.post(
            f"{self.url}/api/onboarding/users",
            json={
                "client_id": CLIENT_ID, "name": "Test", "username": "test",
                "password": "e2e-only", "language": "en",
            },
        ) as r:  # fmt: skip
            code = (await r.json())["auth_code"]
        async with self.http.post(
            f"{self.url}/auth/token",
            data={
                "client_id": CLIENT_ID,
                "grant_type": "authorization_code",
                "code": code,
            },
        ) as r:
            self.token = (await r.json())["access_token"]

    async def api(self, method: str, path: str, data: dict | None = None):
        async with self.http.request(
            method, f"{self.url}/api/{path}", json=data,
            headers={"Authorization": f"Bearer {self.token}"},
        ) as r:  # fmt: skip
            text = await r.text()
            assert r.status < 400, (path, r.status, text)
            return json.loads(text) if text else None

    async def flow(self, data: dict | None = None, flow_id: str | None = None):
        if flow_id is None:
            return await self.api(
                "POST", "config/config_entries/flow", {"handler": "site_link"}
            )
        return await self.api("POST", f"config/config_entries/flow/{flow_id}", data)

    async def state(self, entity: str) -> str:
        states = await self.api("GET", "states")
        return next((s["state"] for s in states if s["entity_id"] == entity), "missing")

    async def wait_state(self, entity: str, value: str, timeout: float) -> float:
        loop = asyncio.get_running_loop()
        start = loop.time()
        while (now := await self.state(entity)) != value:
            assert loop.time() - start < timeout, f"{entity} is {now}, not {value}"
            await asyncio.sleep(0.2)
        return loop.time() - start

    async def entries(self) -> list[dict]:
        return await self.api("GET", "config/config_entries/entry?domain=site_link")

    async def ws_command(self, kind: str, **data) -> dict:
        async with self.http.ws_connect(f"{self.url}/api/websocket") as ws:
            await ws.receive_json()
            await ws.send_json({"type": "auth", "access_token": self.token})
            await ws.receive_json()
            await ws.send_json({"id": 1, "type": kind, **data})
            answer = await ws.receive_json()
            return answer["result"] if answer["success"] else answer["error"]["code"]

    async def issues(self) -> list[str]:
        result = await self.ws_command("repairs/list_issues")
        return [
            i["translation_key"] for i in result["issues"] if i["domain"] == "site_link"
        ]


async def start_main(main: Server) -> dict:
    step = await main.flow()
    assert step["type"] == "menu", step
    step = await main.flow({"next_step_id": "main"}, step["flow_id"])
    assert step["step_id"] == "main", step
    assert step["description_placeholders"]["url"] == main.url
    return await main.flow({}, step["flow_id"])


async def start_remote(remote: Server, url: str) -> dict:
    step = await remote.flow()
    step = await remote.flow({"next_step_id": "remote"}, step["flow_id"])
    return await remote.flow({"name": "Cabin", "url": url}, step["flow_id"])


async def pair(main: Server, remote: Server) -> tuple[dict, dict]:
    m = await start_main(main)
    r = await start_remote(remote, main.url)
    assert r["type"] == "progress", r
    code = r["description_placeholders"]["code"]
    assert re.fullmatch(r"\d{3} \d{3}", code), code
    assert r["description_placeholders"]["name"] == "Home"
    m = await main.flow({"code": code}, m["flow_id"])
    assert m["step_id"] == "approve", m
    assert m["description_placeholders"]["name"] == "Cabin"
    m = await main.flow({}, m["flow_id"])
    for _ in range(50):
        r = await remote.api("GET", f"config/config_entries/flow/{r['flow_id']}")
        if r["type"] != "progress":
            break
        await asyncio.sleep(0.1)
    if r["type"] == "progress_done":
        r = await remote.flow({}, r["flow_id"])
    if r.get("step_id") == "share":
        r = await remote.flow(SHARE, r["flow_id"])
        assert r["step_id"] == "approver", r
        r = await remote.flow({"approver": "off"}, r["flow_id"])
    return m, r


async def status(server: Server, path: str) -> int:
    """HTTP status a stranger gets for a WebSocket request."""
    try:
        async with server.http.ws_connect(f"{server.url}/api/site_link/{path}"):
            return 101
    except aiohttp.WSServerHandshakeError as err:
        return err.status


async def run(base: Path) -> None:
    async with aiohttp.ClientSession() as http:
        Server.http = http
        main, remote = Server(base, "Home", 8201), Server(base, "Cabin", 8202)
        try:
            await asyncio.gather(main.start(), remote.start())
            await scenario(main, remote)
        except BaseException:
            if "--keep" in sys.argv:
                print("servers kept in", base)
            raise
        finally:
            await asyncio.gather(main.stop(), remote.stop())


async def check_updates(main: Server, remote: Server, secret: str) -> None:
    """See and install updates at the remote site, with a code when asked for."""
    entry = (await main.entries())[0]["entry_id"]
    here = (await remote.entries())[0]["entry_id"]
    online = "binary_sensor.rsm_cabin_online"

    async def ws(kind: str, **data):
        return await main.ws_command(f"site_link/{kind}", entry_id=entry, **data)

    async def updates(**data) -> dict:
        path = "config/config_entries/options/flow"
        step = await remote.api("POST", path, {"handler": here})
        step = await remote.api(
            "POST", f"{path}/{step['flow_id']}", {"next_step_id": "updates"}
        )
        return await remote.api("POST", f"{path}/{step['flow_id']}", data)

    async def attributes() -> dict:
        return (await main.api("GET", f"states/{online}"))["attributes"]

    async def until(test, what: str) -> dict:
        for _ in range(50):
            if test(attrs := await attributes()):
                return attrs
            await asyncio.sleep(0.2)
        raise AssertionError((what, await attributes()))

    attrs = await attributes()
    assert attrs["updates"] == "off" and attrs["updates_list"] == [], attrs
    assert await ws("check_updates") == "updates_off"
    assert await ws("install_update", key="update.pump_firmware") == "updates_off"

    step = await updates(updates="show", updates_code=True)
    assert step["type"] == "create_entry", step
    attrs = await until(lambda a: a["updates"] == "show", "show")
    keys = {item["key"]: item for item in attrs["updates_list"]}
    assert set(keys) == {"update.pump_firmware", "update.garage_firmware"}, keys
    pump = keys["update.pump_firmware"]
    assert (pump["installed"], pump["latest"], pump["backup"], pump["install"]) == (
        "1.0.0", "1.1.0", True, True
    ), pump  # fmt: skip
    assert pump["url"] == "https://example.com/pump/1.1.0", pump
    assert keys["update.garage_firmware"]["install"] is False
    assert attrs["update_count"] == 2
    assert await ws("install_update", key="update.pump_firmware") == "updates_off"
    assert await ws("check_updates") is None
    print("ok  updates shown to the main site only when the remote site allows it")

    step = await updates(updates="install", updates_code=True)
    assert step["type"] == "create_entry", step
    await until(lambda a: a["updates"] == "install" and a["updates_code"], "install")
    assert await ws("install_update", key="update.nope") == "no_update"
    assert (
        await ws("install_update", key="update.garage_firmware", code="123456")
        == "no_update"
    )
    assert await ws("install_update", key="update.pump_firmware", code="000000") == (
        "wrong_code"
    )
    assert await ws("install_update", key="update.pump_firmware") == "wrong_code"
    assert await remote.state("input_text.firmware") == "1.0.0"
    assert (
        await ws(
            "install_update",
            key="update.pump_firmware",
            backup=True,
            code=await next_code(secret),
        )
        is None
    )
    await remote.wait_state("input_text.firmware", "1.1.0", 10)
    assert await remote.state("input_boolean.backup_made") == "on"
    notes = json.dumps(await remote.ws_command("persistent_notification/get"))
    assert (
        "started an update of Pump firmware, from 1.0.0 to 1.1.0. "
        "A backup is made first. A code from Test was used."
    ) in notes, notes
    attrs = await until(lambda a: a["update_count"] == 1, "installed")
    assert [i["key"] for i in attrs["updates_list"]] == ["update.garage_firmware"]
    print("ok  an update installed with a code and a backup, others refused")


async def check_restart(main: Server, remote: Server, secret: str) -> None:
    """Restart the remote site from the main site, with a code when there is an approver."""
    entry = (await main.entries())[0]["entry_id"]
    here = (await remote.entries())[0]["entry_id"]
    online = "binary_sensor.rsm_cabin_online"

    async def restart(**data):
        return await main.ws_command("site_link/restart", entry_id=entry, **data)

    async def options(*steps: dict) -> dict:
        path = "config/config_entries/options/flow"
        step = await remote.api("POST", path, {"handler": here})
        for data in steps:
            step = await remote.api("POST", f"{path}/{step['flow_id']}", data)
        return step

    async def attributes() -> dict:
        return (await main.api("GET", f"states/{online}"))["attributes"]

    async def until(key: str, value) -> None:
        for _ in range(50):
            if (await attributes()).get(key) == value:
                return
            await asyncio.sleep(0.2)
        raise AssertionError((key, value, await attributes()))

    assert await restart(target="core", code="123456") == "restart_off"
    step = await options({"next_step_id": "restart"})
    assert step["step_id"] == "restart", step  # an approver is chosen: with a code
    choices = step["data_schema"][0]["selector"]["select"]["options"]
    assert choices == ["off", "core"], choices  # no Supervisor, no computer
    step = await remote.api(
        "POST", f"config/config_entries/options/flow/{step['flow_id']}",
        {"restart": "core"},
    )  # fmt: skip
    assert step["type"] == "create_entry", step
    await until("restart", "core")
    assert (await attributes())["restart_code"] is True
    assert await restart(target="host", code="123456") == "restart_off"
    assert await restart(target="core", code="000000") == "wrong_code"
    assert await restart(target="core") == "wrong_code"
    print("ok  restart is off until the remote site allows it, and needs a code")

    config = remote.dir / "configuration.yaml"
    good = config.read_text()
    config.write_text(good + "broken: [\n")  # YAML that can't be read
    assert await restart(target="core", code=await next_code(secret)) == (
        "config_invalid"
    )
    config.write_text(good)
    assert await main.state(online) == "on"
    print("ok  a configuration with errors is not restarted")

    assert await restart(target="core", code=await next_code(secret)) is None
    notes = json.dumps(await remote.ws_command("persistent_notification/get"))
    assert "restarted Home Assistant. A code from Test was used." in notes, notes
    assert (await attributes())["restarting"] is True
    took = await main.wait_state(online, "off", 60)
    # Home Assistant asks to be started again with exit code 100. The Supervisor
    # or a container's restart policy does that. Here the test does it.
    assert await asyncio.wait_for(remote.proc.wait(), 60) == 100
    await remote.start()
    took += await main.wait_state(online, "on", 120)
    # The remote site connects out before its own web server listens.
    for _ in range(120):
        try:
            if (await remote.api("GET", "config"))["state"] == "RUNNING":
                break
        except aiohttp.ClientError:
            pass
        await asyncio.sleep(0.5)
    assert (await attributes())["restarting"] is False
    print(f"ok  remote site restarted with a code, back after {took:.0f} s")

    step = await options({"next_step_id": "approver"}, {"approver": "off"})
    assert step["type"] == "create_entry", step
    await until("restart_code", False)
    step = await options({"next_step_id": "restart"})
    assert step["step_id"] == "restart_no_code", step
    step = await remote.api(
        "POST", f"config/config_entries/options/flow/{step['flow_id']}",
        {"restart": "off"},
    )  # fmt: skip
    await until("restart", "off")
    assert await restart(target="core") == "restart_off"
    step = await options(
        {"next_step_id": "updates"}, {"updates": "install", "updates_code": True}
    )
    assert step["errors"] == {"updates_code": "needs_approver"}, step
    step = await options(
        {"next_step_id": "updates"}, {"updates": "install", "updates_code": False}
    )
    assert step["type"] == "create_entry", step
    await until("updates_code", False)
    step = await options(
        {"next_step_id": "updates"}, {"updates": "off", "updates_code": False}
    )
    await until("updates", "off")
    assert (await attributes())["updates_list"] == []
    print("ok  without an approver no code is asked for, and it can be turned off")
    await asyncio.sleep(3)  # the response time is measured a second after connecting


async def check_saver(main: Server, remote: Server) -> None:
    """Save data follows a lock, and a change by hand holds until the next change."""
    saver = "switch.rsm_home_save_data"
    entry = (await remote.entries())[0]["entry_id"]

    async def options(*steps: dict) -> dict:
        step = await remote.api(
            "POST", "config/config_entries/options/flow", {"handler": entry}
        )
        for data in steps:
            step = await remote.api(
                "POST", f"config/config_entries/options/flow/{step['flow_id']}", data
            )
        return step

    step = await options(
        {"next_step_id": "save_data"},
        {"save_data_entity": "lock.front_door"},
    )
    assert step["step_id"] == "save_data_state", step
    assert step["description_placeholders"]["entity"] == "Front door", step
    step = await remote.api(
        "POST", f"config/config_entries/options/flow/{step['flow_id']}",
        {"save_data_state": "locked"},
    )  # fmt: skip
    assert step["type"] == "create_entry", step
    assert await remote.state(saver) == "off"

    await call(remote, "lock/lock", entity_id="lock.front_door")
    await remote.wait_state(saver, "on", 5)
    online = await remote.api("GET", "states/binary_sensor.rsm_home_online")
    assert online["attributes"]["save_data_auto"] == ["lock.front_door", "locked"]
    for _ in range(50):
        main_online = await main.api("GET", "states/binary_sensor.rsm_cabin_online")
        if main_online["attributes"]["saving"] is True:
            break
        await asyncio.sleep(0.2)
    assert main_online["attributes"]["saving"] is True
    await call(remote, "switch/turn_off", entity_id=saver)
    await asyncio.sleep(1)
    assert await remote.state(saver) == "off"  # by hand, until the next change
    await call(remote, "lock/unlock", entity_id="lock.front_door")
    await asyncio.sleep(1)
    assert await remote.state(saver) == "off"
    await call(remote, "lock/lock", entity_id="lock.front_door")
    await remote.wait_state(saver, "on", 5)
    await call(remote, "lock/unlock", entity_id="lock.front_door")
    await remote.wait_state(saver, "off", 5)

    step = await options({"next_step_id": "save_data"}, {})
    assert step["type"] == "create_entry", step
    await call(remote, "lock/lock", entity_id="lock.front_door")
    await asyncio.sleep(1)
    assert await remote.state(saver) == "off"
    online = await remote.api("GET", "states/binary_sensor.rsm_home_online")
    assert "save_data_auto" not in online["attributes"]
    print("ok  save data follows a lock, a change by hand holds, and it can be stopped")


async def history(server: Server) -> tuple[list[int], dict]:
    entry = (await server.entries())[0]["entry_id"]
    data = await server.ws_command("site_link/history", entry_id=entry)
    total = [sum(row[i] for row in data["hours"]) for i in range(1, 5)]
    return total, data


async def check_history(main: Server, remote: Server) -> None:
    """Time is counted per state, drops are counted, and it survives a restart."""
    (on, paused, off, drops), data = await history(main)
    assert on > 60 and off > 0 and drops >= 2, (on, paused, off, drops)
    days = [sum(row[i] for row in data["days"]) for i in range(1, 5)]
    assert days == [on, paused, off, drops], (days, on, paused, off, drops)
    assert (main.dir / ".storage").joinpath(
        f"site_link.history.{(await main.entries())[0]['entry_id']}"
    ).stat().st_mode & 0o77 == 0
    (r_on, *_), _data = await history(remote)
    assert r_on > 60, r_on
    print(
        f"ok  history kept over a restart: {on} s connected, {off} s offline, {drops} drops"
    )


async def call(server: Server, action: str, **data) -> int:
    """Call an action and return the HTTP status."""
    async with server.http.post(
        f"{server.url}/api/services/{action}",
        json=data,
        headers={"Authorization": f"Bearer {server.token}"},
    ) as r:
        return r.status


async def check_sharing(main: Server, remote: Server) -> None:
    lamp, plug = "light.rsm_cabin_porch", "switch.rsm_cabin_heater"
    await main.wait_state("sensor.rsm_cabin_indoor", "8.4", 10)
    states = {s["entity_id"]: s for s in await main.api("GET", "states")}
    assert (
        states["sensor.rsm_cabin_indoor"]["attributes"]["device_class"] == "temperature"
    )
    assert states["sensor.rsm_cabin_indoor"]["attributes"]["friendly_name"] == (
        "Cabin Indoor temperature"
    )
    assert states["binary_sensor.rsm_cabin_leak"]["state"] == "off"
    assert "binary_sensor.rsm_cabin_pump" in states
    assert "switch.rsm_cabin_pump" not in states
    assert "secret-value" not in json.dumps(list(states.values()))
    print("ok  shared entities arrive as rsm_ entities, the rest stays private")

    await call(remote, "input_boolean/turn_on", entity_id="input_boolean.pump")
    took = await main.wait_state("binary_sensor.rsm_cabin_leak", "on", 5)
    print(f"ok  a change at the remote site shows after {took:.1f} s")
    await call(remote, "input_boolean/turn_off", entity_id="input_boolean.pump")

    assert await call(main, "light/turn_on", entity_id=lamp, brightness=100) == 200
    await main.wait_state(lamp, "on", 5)
    assert await remote.state("light.porch") == "on"
    assert float(await remote.state("input_number.lamp")) == 100
    assert await call(main, "switch/turn_on", entity_id=plug) == 200
    await main.wait_state(plug, "on", 5)
    assert await call(main, "switch/turn_off", entity_id=plug) == 200
    await main.wait_state(plug, "off", 5)
    assert await remote.state("switch.heater") == "off"
    print("ok  approved light and plug are controlled from the main site")

    online = "binary_sensor.rsm_cabin_online"
    assert states[online]["attributes"]["icon"] == "mdi:cabin-a-frame"
    entry = (await main.entries())[0]["entry_id"]
    step = await main.api(
        "POST", "config/config_entries/options/flow", {"handler": entry}
    )
    step = await main.api(
        "POST", f"config/config_entries/options/flow/{step['flow_id']}",
        {"icon": "mdi:sail-boat"},
    )  # fmt: skip
    assert step["type"] == "create_entry", step
    await asyncio.sleep(1)
    await main.wait_state(online, "on", 10)
    states = {s["entity_id"]: s for s in await main.api("GET", "states")}
    assert states[online]["attributes"]["icon"] == "mdi:sail-boat"
    print("ok  cabin icon by default, and any other can be chosen")

    entry = (await remote.entries())[0]["entry_id"]
    step = await remote.api(
        "POST", "config/config_entries/options/flow", {"handler": entry}
    )
    step = await remote.api(
        "POST", f"config/config_entries/options/flow/{step['flow_id']}",
        {"next_step_id": "share"},
    )  # fmt: skip
    step = await remote.api(
        "POST", f"config/config_entries/options/flow/{step['flow_id']}",
        {"share": ["sensor.indoor", "switch.heater"], "control": ["light.porch"]},
    )  # fmt: skip
    assert step["type"] == "create_entry", step
    await main.wait_state("binary_sensor.rsm_cabin_heater", "off", 15)
    await main.wait_state(plug, "missing", 5)
    await main.wait_state("binary_sensor.rsm_cabin_leak", "missing", 5)
    print("ok  withdrawn approval turns the plug read-only, unshared sensor is gone")


def totp(secret: str) -> str:
    """Do what an authenticator app does (RFC 6238)."""
    key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    digest = hmac.digest(key, struct.pack(">Q", int(time.time() // 30)), "sha1")
    start = digest[-1] & 15
    number = int.from_bytes(digest[start : start + 4]) & 0x7FFFFFFF
    return f"{number % 1_000_000:06}"


async def next_code(secret: str) -> str:
    """Wait for a code that was not used yet."""
    await asyncio.sleep(30.5 - time.time() % 30)
    return totp(secret)


async def check_manage(main: Server, remote: Server) -> str:
    """Change what is shared from the main site, approved with a code."""
    entry = (await main.entries())[0]["entry_id"]
    here = (await remote.entries())[0]["entry_id"]

    async def ask(command: str, **data):
        return await main.ws_command(
            f"site_link/sharing/{command}", entry_id=entry, **data
        )

    async def options(*steps: dict) -> dict:
        path = "config/config_entries/options/flow"
        step = await remote.api("POST", path, {"handler": here})
        for data in steps:
            step = await remote.api("POST", f"{path}/{step['flow_id']}", data)
        return step

    assert (await ask("list"))["manage"] is False
    assert await ask("open", code="123456") == "manage_off"
    assert await ask("remove", entities=["sensor.indoor"]) == "manage_off"
    assert await main.state("sensor.rsm_cabin_indoor") == "8.4"
    print("ok  no changes from the main site until the remote site allows it")

    # An authenticator app in Home Assistant's own register, under Profile > Security.
    async with remote.http.ws_connect(f"{remote.url}/api/websocket") as ws:
        await ws.receive_json()
        await ws.send_json({"type": "auth", "access_token": remote.token})
        await ws.receive_json()
        await ws.send_json({"id": 1, "type": "auth/setup_mfa", "mfa_module_id": "totp"})
        step = (await ws.receive_json())["result"]
        secret = step["description_placeholders"]["code"]
        await ws.send_json(
            {
                "id": 2,
                "type": "auth/setup_mfa",
                "flow_id": step["flow_id"],
                "user_input": {"code": totp(secret)},
            }
        )
        assert (await ws.receive_json())["result"]["type"] == "create_entry"

    step = await options({"next_step_id": "approver"})
    user = step["data_schema"][0]["selector"]["select"]["options"][1]["value"]
    wrong = {"approver": user, "code": "000000"}
    step = await options({"next_step_id": "approver"}, wrong)
    assert step["errors"] == {"code": "wrong_app_code"}, step
    code = await next_code(secret)
    step = await options({"next_step_id": "approver"}, {"approver": user, "code": code})
    assert step["type"] == "create_entry", step
    for _ in range(20):
        if (await ask("list"))["manage"]:
            break
        await asyncio.sleep(0.2)
    assert (await ask("list"))["manage"] is True
    print("ok  turned on at the remote site with Home Assistant's own authenticator")

    before = await main.state("sensor.rsm_cabin_disconnects")
    assert await ask("open", code=code) == "wrong_code"  # already used
    assert await ask("open", code="12345") == "wrong_code"
    change = {
        "share": ["sensor.indoor", "sensor.private"],
        "control": ["switch.heater"],
    }
    assert await ask("save", **change) == "expired"
    assert await main.state("sensor.rsm_cabin_private") == "missing"
    print("ok  wrong and used codes refused, and nothing is saved without a code")

    items = (await ask("open", code=await next_code(secret)))["items"]
    found = {item["id"]: item for item in items}
    assert found["light.porch"]["level"] == "control"
    assert found["sensor.private"] == {
        "id": "sensor.private", "name": "Not shared", "area": "", "level": "",
    }  # fmt: skip
    assert "secret-value" not in json.dumps(items)
    assert not [i for i in found if "rsm_" in i or i.startswith("input_")]
    assert not [i for i in found if i.startswith("camera.")]
    cheat = {"share": ["camera.demo"], "control": []}
    assert await ask("save", **cheat) == "not_allowed"
    bad = {"share": ["input_boolean.pump"], "control": []}
    assert await ask("save", **bad) == "not_allowed"
    assert await ask("save", **change) is None
    await main.wait_state("sensor.rsm_cabin_private", "secret-value", 5)
    await main.wait_state("switch.rsm_cabin_heater", "off", 5)
    await main.wait_state("light.rsm_cabin_porch", "missing", 5)
    assert await ask("save", share=[], control=[]) == "expired"
    assert (
        await call(main, "switch/turn_on", entity_id="switch.rsm_cabin_heater") == 200
    )
    await main.wait_state("switch.rsm_cabin_heater", "on", 5)
    assert await main.state("sensor.rsm_cabin_disconnects") == before
    notes = json.dumps(await remote.ws_command("persistent_notification/get"))
    assert "Not shared (sensor.private): shown" in notes and "wrong code" in notes
    print("ok  one code gives one change, without losing the connection")

    assert await ask("remove", entities=["sensor.private"]) is None
    await main.wait_state("sensor.rsm_cabin_private", "missing", 5)
    print("ok  removed from the main site without a code")

    # At the remote site itself, for the checks that follow.
    async def local(command: str, **data):
        return await remote.ws_command(
            f"site_link/sharing/{command}", entry_id=here, **data
        )

    assert (await local("open"))["items"]
    assert await local("save", share=["sensor.indoor"], control=["light.porch"]) is None
    await main.wait_state("light.rsm_cabin_porch", "on", 5)
    print("ok  changed at the remote site without a code")
    return secret


async def live_status(server: Server, entry: str) -> dict:
    """Return the first message of the live status."""
    async with server.http.ws_connect(f"{server.url}/api/websocket") as ws:
        await ws.receive_json()
        await ws.send_json({"type": "auth", "access_token": server.token})
        await ws.receive_json()
        await ws.send_json(
            {"id": 1, "type": "site_link/status/subscribe", "entry_id": entry}
        )
        assert (await ws.receive_json())["success"]
        return (await ws.receive_json())["event"]


async def check_status(main: Server, remote: Server, online: str) -> None:
    """Live status, last seen, and the connection test."""
    at_main = (await main.entries())[0]["entry_id"]
    at_remote = (await remote.entries())[0]["entry_id"]

    async def test(server: Server, entry: str) -> tuple[bool, dict]:
        result = await server.ws_command("site_link/test", entry_id=entry)
        return result["ok"], {s["key"]: s["problem"] for s in result["steps"]}

    for server, entry in ((main, at_main), (remote, at_remote)):
        live = await live_status(server, entry)
        assert live["status"] == "connected" and 0 <= live["age"] < 35, live
        assert isinstance(live["latency"], int), live

    before = await main.state("sensor.rsm_cabin_disconnects")
    ok, steps = await test(remote, at_remote)
    assert ok and list(steps) == [
        "address", "identity", "pairing", "answer", "clock", "live",
    ], steps  # fmt: skip
    ok, steps = await test(main, at_main)
    assert ok and list(steps) == ["answer", "clock", "shared", "own_address"], steps
    assert await main.state("sensor.rsm_cabin_disconnects") == before
    assert not await main.issues()
    live = await live_status(main, at_main)
    assert live["age"] < 2, live
    print("ok  live status and a test from both sites, connection undisturbed")

    # Frozen: the test notices at once what the heartbeat takes 75 seconds to see.
    remote.proc.send_signal(19)
    started = time.monotonic()
    ok, steps = await test(main, at_main)
    assert not ok and steps["answer"] == "no_answer", steps
    await main.wait_state(online, "off", 5)
    took = time.monotonic() - started
    remote.proc.send_signal(18)
    await main.wait_state(online, "on", 30)
    print(f"ok  a test finds a frozen site after {took:.0f} s")

    await remote.stop()
    await main.stop()
    await main.start()
    await asyncio.sleep(3)
    live = await live_status(main, at_main)
    assert live["status"] == "connecting" and 3 < live["age"] < 120, live
    ok, steps = await test(main, at_main)
    assert not ok and steps == {"live": "offline", "own_address": None}, steps
    await main.stop()
    await remote.start()
    await asyncio.sleep(3)
    ok, steps = await test(remote, at_remote)
    assert not ok and steps == {"address": "refused", "live": "offline"}, steps
    await asyncio.sleep(25)  # so that the next attempt is some time away
    await main.start()
    for _ in range(40):
        ok, steps = await test(remote, at_remote)
        if steps.get("answer", 0) is None:
            break
        await asyncio.sleep(0.3)
    await main.wait_state(online, "on", 5)
    print("ok  last seen survives a restart, and a test that works reconnects")


async def check_camera(main: Server, remote: Server) -> None:
    """Still pictures: only when shared, without what the camera adds to the file."""
    here = (await remote.entries())[0]["entry_id"]
    there = (await main.entries())[0]["entry_id"]
    camera, mirror = "camera.yard", "camera.rsm_cabin_yard"

    def paint(color: str) -> None:
        picture = Image.effect_noise((1920, 1080), 60).convert("RGB")
        picture.paste(color, (0, 0, 960, 1080))
        exif = Image.Exif()
        exif[0x010F] = "SECRET-SERIAL"
        path = remote.dir / "www" / "yard.jpg"
        picture.save(path, exif=exif, comment=b"SECRET-COMMENT", quality=95)

    (remote.dir / "www").mkdir(exist_ok=True)
    paint("red")
    flow = "config/config_entries/flow"
    step = await remote.api("POST", flow, {"handler": "local_file"})
    path = str(remote.dir / "www" / "yard.jpg")
    step = await remote.api("POST", f"{flow}/{step['flow_id']}", {"file_path": path})
    assert step["type"] == "create_entry", step
    await remote.wait_state(camera, "idle", 10)

    async def local(command: str, **data):
        return await remote.ws_command(
            f"site_link/sharing/{command}", entry_id=here, **data
        )

    async def picture(**data):
        return await main.ws_command("site_link/picture", entity_id=mirror, **data)

    async def content() -> bytes:
        async with main.http.get(
            f"{main.url}/api/camera_proxy/{mirror}",
            headers={"Authorization": f"Bearer {main.token}"},
        ) as r:
            return await r.read() if r.status == 200 else b""

    assert await main.state(mirror) == "missing"
    assert camera in {i["id"] for i in (await local("open"))["items"]}
    share = ["sensor.indoor", camera]
    assert await local("save", share=share, control=["light.porch"]) is None
    await main.wait_state(mirror, "idle", 5)
    states = json.dumps(await main.api("GET", "states"))
    token = next(
        s["attributes"]["access_token"]
        for s in await remote.api("GET", "states")
        if s["entity_id"] == camera
    )
    assert token not in states

    assert (await picture())["problem"] is None
    first = await content()
    with Image.open(io.BytesIO(first)) as image:
        assert image.format == "JPEG" and image.size == (1280, 720)
        red, green, _ = image.getpixel((100, 100))
        assert red > 200 and green < 60
    assert b"SECRET" in (remote.dir / "www" / "yard.jpg").read_bytes()
    assert b"SECRET" not in first

    paint("blue")
    assert (await picture())["problem"] is None
    assert await content() == first  # not a new one just because someone looks
    assert (await picture(new=True))["problem"] == "too_soon"
    await asyncio.sleep(5)
    both = await asyncio.gather(picture(new=True), picture(new=True))
    assert [b["problem"] for b in both] == [None, None], both
    second = await content()
    assert second != first
    print(f"ok  still pictures, {len(second) // 1024} kB, without hidden information")

    assert (
        await call(remote, "switch/turn_on", entity_id="switch.rsm_home_save_data")
        == 200
    )
    await asyncio.sleep(6)
    saving = await main.api("GET", "states/binary_sensor.rsm_cabin_online")
    assert saving["attributes"]["saving"] is True, saving["attributes"]
    assert (await picture(new=True))["problem"] == "too_soon"
    await asyncio.sleep(25)
    assert (await picture(new=True))["problem"] is None
    small = await content()
    with Image.open(io.BytesIO(small)) as image:
        assert image.size == (640, 360)
    assert (
        await call(remote, "switch/turn_off", entity_id="switch.rsm_home_save_data")
        == 200
    )
    print(f"ok  saving data, {len(small) // 1024} kB")

    assert await main.ws_command(
        "site_link/sharing/remove", entry_id=there, entities=[camera]
    ) in (None, "manage_off")
    assert await local("save", share=["sensor.indoor"], control=["light.porch"]) is None
    await main.wait_state(mirror, "missing", 5)
    assert await content() == b""
    print("ok  a camera that is no longer shared is gone, with its picture")


async def setup_mfa(server: Server) -> str:
    """Turn on the authenticator app for the test user, and return its secret."""
    async with server.http.ws_connect(f"{server.url}/api/websocket") as ws:
        await ws.receive_json()
        await ws.send_json({"type": "auth", "access_token": server.token})
        await ws.receive_json()
        await ws.send_json({"id": 1, "type": "auth/setup_mfa", "mfa_module_id": "totp"})
        step = (await ws.receive_json())["result"]
        secret = step["description_placeholders"]["code"]
        await ws.send_json(
            {
                "id": 2,
                "type": "auth/setup_mfa",
                "flow_id": step["flow_id"],
                "user_input": {"code": totp(secret)},
            }
        )
        assert (await ws.receive_json())["result"]["type"] == "create_entry"
    return secret


async def check_package(main: Server, remote: Server, online: str) -> None:
    """Pair with a file instead of being at both sites."""

    async def make() -> bytes:
        step = await main.flow()
        assert "main_package" in step["menu_options"], step
        step = await main.flow({"next_step_id": "main_package"}, step["flow_id"])
        if step["type"] == "abort":
            return step["reason"].encode()
        user = step["data_schema"][0]["selector"]["select"]["options"][0]["value"]
        wrong = {"approver": user, "days": 7, "code": "000000"}
        step = await main.flow(wrong, step["flow_id"])
        assert step["errors"] == {"code": "wrong_app_code"}, step
        right = {**wrong, "code": await next_code(main.secret)}
        step = await main.flow(right, step["flow_id"])
        link = step["description_placeholders"]["link"].split('"')[1]
        async with main.http.get(main.url + link) as r:  # no login needed
            assert r.status == 200 and "attachment" in r.headers["Content-Disposition"]
            data = await r.read()
        guide = step["description_placeholders"]["guide"].split('"')[1]
        async with main.http.get(main.url + guide) as r:
            assert r.status == 200, r.status
            assert r.headers["Content-Type"].startswith("text/markdown"), r.headers
            assert 'filename="connection.md"' in r.headers["Content-Disposition"]
            text = await r.text()
        content = json.loads(data)
        assert text.startswith(f"# Connect to {content['main']}"), text[:80]
        for part in (content["url"], content["approver"], "remote-site-home.rsm"):
            assert part in text, (part, text)
        assert content["package"] not in text and content["key"] not in text
        assert (await main.flow({}, step["flow_id"]))["reason"] == "package_made"
        return data

    async def use(data: bytes, code: str) -> dict:
        form = aiohttp.FormData()
        form.add_field("file", data, filename="remote-site-home.rsm")
        async with remote.http.post(
            f"{remote.url}/api/file_upload",
            data=form,
            headers={"Authorization": f"Bearer {remote.token}"},
        ) as r:
            file_id = (await r.json())["file_id"]
        step = await remote.flow()
        step = await remote.flow({"next_step_id": "remote_package"}, step["flow_id"])
        data = {"file": file_id, "name": "Cabin", "code": code}
        return await remote.flow(data, step["flow_id"])

    assert await make() == b"no_approver"
    secret = main.secret = await setup_mfa(main)
    package = await make()
    content = json.loads(package)
    assert set(content) == {
        "format", "version", "main", "url", "key", "package", "approver", "expires",
    }, content  # fmt: skip
    identity = json.loads((main.dir / ".storage/site_link.identity").read_text())
    assert identity["data"]["private_key"] not in package.decode()
    print("ok  pairing file made with a code, and without secrets that work alone")

    first = await use(package, "000000")
    assert first["errors"] == {"code": "package_wrong_code"}, first
    assert [f["name"] for f in first["data_schema"]] == ["name", "code"], first
    step = await use(b"not a package", "000000")
    assert step["errors"] == {"file": "not_a_package"}, step
    forged = json.dumps({**content, "key": "ab" * 32}).encode()
    step = await use(forged, await next_code(secret))
    assert step["errors"] == {"base": "package_other_site"}, step
    # The file is kept after a wrong code, so only a new code is needed.
    data = {"name": "Cabin", "code": await next_code(secret)}
    step = await remote.flow(data, first["flow_id"])
    assert step["step_id"] == "share", step
    step = await remote.flow(SHARE, step["flow_id"])
    step = await remote.flow({"approver": "off"}, step["flow_id"])
    assert step["type"] == "create_entry", step
    await main.wait_state(online, "on", 10)
    assert await main.state("sensor.rsm_cabin_indoor") == "8.4"
    assert not await main.issues()
    print("ok  wrong code and another server refused, then paired with the file")

    step = await use(package, await next_code(secret))
    assert step["errors"] == {"base": "package_used"}, step
    unused = await make()
    step = await main.flow()
    step = await main.flow({"next_step_id": "withdraw"}, step["flow_id"])
    assert (await main.flow({}, step["flow_id"]))["reason"] == "withdrawn"
    step = await use(unused, await next_code(secret))
    assert step["errors"] == {"base": "package_used"}, step
    print("ok  a used or withdrawn file can't be used again")


async def check_reconnect(main: Server, remote: Server, online: str) -> None:
    entry = {"config_entry_id": (await remote.entries())[0]["entry_id"]}
    main_entry = {"config_entry_id": (await main.entries())[0]["entry_id"]}
    status = "sensor.rsm_cabin_status"

    assert await call(remote, "site_link/pause", **entry, hours=4) == 200
    await main.wait_state(online, "off", 5)
    assert (
        await main.state(status)
        == await remote.state("sensor.rsm_home_status")
        == "paused"
    )
    assert await main.state("sensor.rsm_cabin_next_attempt") == await remote.state(
        "sensor.rsm_home_next_attempt"
    )
    assert await main.state("light.rsm_cabin_porch") == "unavailable"
    assert await call(main, "light/turn_off", entity_id="light.rsm_cabin_porch") == 200
    assert await call(main, "site_link/reconnect", **main_entry) >= 400
    assert await call(main, "site_link/pause", **main_entry, hours=1) == 400
    await asyncio.sleep(6)
    assert await main.state(online) == "off"
    assert await call(remote, "site_link/reconnect", **entry) == 200
    took = await main.wait_state(online, "on", 5)
    assert await main.state(status) == "connected"
    assert await remote.state("light.porch") == "on"
    print(f"ok  paused for 4 h on both sites, reconnect now took {took:.1f} s")

    before = await main.state("sensor.rsm_cabin_connected_since")
    await call(main, "button/press", entity_id="button.rsm_cabin_reconnect")
    for _ in range(50):
        since = await main.state("sensor.rsm_cabin_connected_since")
        if since not in (before, "unknown"):
            break
        await asyncio.sleep(0.2)
    assert since not in (before, "unknown")
    print("ok  reconnected from the main site")


async def scenario(main: Server, remote: Server) -> None:
    online, seen = "binary_sensor.rsm_cabin_online", "binary_sensor.rsm_home_online"

    # Nothing is exposed until pairing starts.
    step = await main.flow()
    assert await status(main, "pair") == await status(main, "connect") == 404
    await main.api("DELETE", f"config/config_entries/flow/{step['flow_id']}")
    r = await start_remote(remote, main.url)
    assert r["errors"] == {"base": "cannot_connect"}, r
    r = await remote.flow({"name": "Cabin", "url": "http://example.com"}, r["flow_id"])
    assert r["errors"] == {"url": "invalid_url"}, r
    await remote.api("DELETE", f"config/config_entries/flow/{r['flow_id']}")
    print("ok  closed before pairing, and bad addresses are refused")

    m = await start_main(main)
    assert await status(main, "pair") == 101
    await main.api("DELETE", f"config/config_entries/flow/{m['flow_id']}")
    assert await status(main, "pair") == 404
    print("ok  pairing endpoint closes with the wizard")

    m = await start_main(main)
    for attempt in range(5):
        m = await main.flow({"code": "abc"}, m["flow_id"])
        assert (m["type"] == "abort") == (attempt == 4), m
    assert m["reason"] == "too_many_attempts", m
    assert await status(main, "pair") == 404
    print("ok  five wrong codes close the window")

    m = await start_main(main)
    r = await start_remote(remote, main.url)
    await main.api("DELETE", f"config/config_entries/flow/{m['flow_id']}")
    await asyncio.sleep(1)
    r = await remote.api("GET", f"config/config_entries/flow/{r['flow_id']}")
    if r["type"] == "progress_done":
        r = await remote.flow({}, r["flow_id"])
    assert r["type"] == "abort" and r["reason"] == "rejected", r
    assert not await main.entries() and not await remote.entries()
    print("ok  closing the main wizard rejects the remote site")

    m, r = await pair(main, remote)
    assert m["type"] == r["type"] == "create_entry", (m, r)
    took = await main.wait_state(online, "on", 10)
    await remote.wait_state(seen, "on", 10)
    assert await status(main, "pair") == 404
    print(f"ok  paired, and online after {took:.1f} s")

    for server in (main, remote):
        notes = await server.ws_command("persistent_notification/get")
        assert any("was paired" in n["message"] for n in notes)
        identity = server.dir / ".storage/site_link.identity"
        assert identity.stat().st_mode & 0o77 == 0
        key = json.loads(identity.read_text())["data"]["private_key"]
        others = [p for p in (server.dir / ".storage").iterdir() if p != identity]
        assert not any(key in p.read_text() for p in others)
        assert key not in (server.dir / "e2e.log").read_text()
    print("ok  both sites are notified, and private keys stay in one private file")

    await asyncio.sleep(32)
    assert (await remote.state("sensor.rsm_home_latency")).isdigit()
    assert await main.state("sensor.rsm_cabin_source") == "127.0.0.1"
    print("ok  heartbeat measured")

    await check_sharing(main, remote)
    secret = await check_manage(main, remote)
    await check_camera(main, remote)
    await check_saver(main, remote)
    await check_updates(main, remote, secret)
    await check_restart(main, remote, secret)
    await check_status(main, remote, online)
    await check_reconnect(main, remote, online)

    await remote.stop(kill=True)
    took = await main.wait_state(online, "off", 80)
    print(f"ok  remote process killed, noticed after {took:.1f} s")
    await remote.start()
    took = await main.wait_state(online, "on", 30)
    print(f"ok  reconnected by itself {took:.1f} s after the start")

    # A frozen process keeps its socket open, like a lost mobile connection.
    remote.proc.send_signal(19)
    took = await main.wait_state(online, "off", 80)
    print(f"ok  remote frozen without closing, noticed after {took:.1f} s")
    remote.proc.send_signal(18)
    await main.wait_state(online, "on", 30)

    await main.stop()
    await remote.wait_state(seen, "off", 20)
    await main.start()
    took = await main.wait_state(online, "on", 60)
    print(f"ok  main restarted, remote came back {took:.1f} s after the start")

    await check_history(main, remote)

    entry = (await remote.entries())[0]["entry_id"]
    async with remote.http.post(
        f"{remote.url}/api/config/config_entries/flow",
        json={"handler": "site_link", "entry_id": entry},
        headers={"Authorization": f"Bearer {remote.token}"},
    ) as resp:
        step = await resp.json()
    assert step["step_id"] == "reconfigure", step
    step = await remote.flow({"url": remote.url}, step["flow_id"])
    assert step["errors"] == {"base": "not_the_same_site"}, step
    step = await remote.flow({"url": f"http://localhost:{main.port}"}, step["flow_id"])
    assert step["reason"] == "reconfigure_successful", step
    await main.wait_state(online, "on", 10)
    print("ok  address changed without pairing again, wrong site refused")

    entry = (await main.entries())[0]["entry_id"]
    await main.api("DELETE", f"config/config_entries/entry/{entry}")
    for _ in range(100):
        if "revoked" in await remote.issues():
            break
        await asyncio.sleep(0.2)
    assert await remote.issues() == ["revoked"]
    print("ok  revoked on the main site, remote stopped and shows a repair")

    m, r = await pair(main, remote)
    assert m["type"] == "create_entry" and r["reason"] == "paired_again", (m, r)
    await main.wait_state(online, "on", 10)
    assert not await remote.issues()
    print("ok  paired again after revoking")

    entry = (await remote.entries())[0]["entry_id"]
    await remote.api("DELETE", f"config/config_entries/entry/{entry}")
    await main.wait_state(online, "off", 10)
    assert await main.issues() == ["site_left"]
    print("ok  removed on the remote site, main site shows a repair")

    await check_package(main, remote, online)

    for server in (main, remote):
        log = (server.dir / "e2e.log").read_text()
        bad = [
            line
            for line in log.splitlines()
            if re.search("site_link|ERROR", line)
            and re.search("ERROR|Traceback|Exception", line)
            and "turbojpeg" not in line
            and "Cabin is offline" not in line  # asked for in check_reconnect
            and "annotatedyaml" not in line  # the broken YAML in check_restart
        ]
        assert not bad, (server.name, bad[:5])
    print("ok  no errors in either log")


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp(prefix="site_link_e2e_"))
    try:
        asyncio.run(run(folder))
    finally:
        if "--keep" not in sys.argv:
            shutil.rmtree(folder, ignore_errors=True)
