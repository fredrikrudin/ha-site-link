"""End-to-end test: two real Home Assistant servers pair with each other.

Usage, in an environment with homeassistant installed:
    python tests/e2e.py [--keep]
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

import aiohttp

REPO = Path(__file__).resolve().parent.parent
CLIENT_ID = "http://e2e.local/"
DEVICES = """
input_boolean: {lamp: {}, plug: {}, pump: {}}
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
                    if r.status == 200:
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

    async def ws_command(self, kind: str) -> dict:
        async with self.http.ws_connect(f"{self.url}/api/websocket") as ws:
            await ws.receive_json()
            await ws.send_json({"type": "auth", "access_token": self.token})
            await ws.receive_json()
            await ws.send_json({"id": 1, "type": kind})
            return (await ws.receive_json())["result"]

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
        {"share": ["sensor.indoor", "switch.heater"], "control": ["light.porch"]},
    )  # fmt: skip
    assert step["type"] == "create_entry", step
    await main.wait_state("binary_sensor.rsm_cabin_heater", "off", 15)
    await main.wait_state(plug, "missing", 5)
    await main.wait_state("binary_sensor.rsm_cabin_leak", "missing", 5)
    print("ok  withdrawn approval turns the plug read-only, unshared sensor is gone")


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

    for server in (main, remote):
        log = (server.dir / "e2e.log").read_text()
        bad = [
            line
            for line in log.splitlines()
            if re.search("site_link|ERROR", line)
            and re.search("ERROR|Traceback|Exception", line)
            and "turbojpeg" not in line
            and "Cabin is offline" not in line  # asked for in check_reconnect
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
