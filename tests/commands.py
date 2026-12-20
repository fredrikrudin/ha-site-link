"""Commands that a hijacked main site could send must be refused.

Usage, in an environment with homeassistant installed:
    python tests/commands.py
"""

import asyncio
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace

from homeassistant.config_entries import ConfigEntries
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr, entity_registry as er

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from custom_components.site_link.share import Sharer


async def main() -> None:
    hass = HomeAssistant(tempfile.mkdtemp())
    hass.config_entries = ConfigEntries(hass, {})
    await hass.config_entries.async_initialize()
    dr.async_setup(hass)
    await dr.async_load(hass, load_empty=True)
    await er.async_load(hass, load_empty=True)
    calls: list[ServiceCall] = []
    for domain in ("light", "switch", "lock", "homeassistant"):
        for service in ("turn_on", "turn_off", "toggle", "unlock", "restart"):
            hass.services.async_register(domain, service, calls.append)
    for entity_id in ("light.ok", "switch.ok", "switch.pump", "lock.door"):
        hass.states.async_set(entity_id, "off")
    hass.states.async_set("switch.gone", "unavailable")
    entry = SimpleNamespace(
        title="Home",
        options={
            "share": ["switch.pump", "lock.door"],
            # A lock must stay out even if it ends up in the stored options.
            "control": ["light.ok", "switch.ok", "switch.gone", "lock.door"],
        },
    )
    sharer = Sharer(hass, entry, None)

    async def send(entity, service="turn_on", data=None, age=0.0, **extra):
        message = {"entity": entity, "service": service, "data": data}
        message |= {"time": time.time() - age, **extra}
        return await sharer._try_command(message)

    refused = {
        "shared but not approved": await send("switch.pump"),
        "lock": await send("lock.door", "unlock"),
        "never shared": await send("switch.other"),
        "several at once": await send(["light.ok", "switch.pump"]),
        "all": await send("all"),
        "other service": await send("light.ok", "toggle"),
        "other domain": await send("light.ok", "homeassistant.restart"),
        "service as list": await send("light.ok", ["turn_on"]),
        "other target in data": await send(
            "light.ok", data={"entity_id": "switch.pump"}
        ),
        "data for a switch": await send("switch.ok", data={"brightness": 1}),
        "brightness out of range": await send("light.ok", data={"brightness": 999}),
        "data as text": await send("light.ok", data="x"),
    }
    assert set(refused.values()) == {"not_allowed"}, refused
    assert await send("light.ok", age=3600) == "too_old"
    assert await send("light.ok", age=-3600) == "too_old"
    assert await send("light.ok", time="now") == "too_old"
    assert await send("light.ok", time=float("nan")) == "too_old"
    assert await send("switch.gone") == "unavailable"
    await hass.async_block_till_done()
    assert not calls

    assert await send("light.ok", data={"brightness": 10}) is None
    assert await send("switch.ok", "turn_off") is None
    assert [(c.domain, c.service, dict(c.data)) for c in calls] == [
        ("light", "turn_on", {"entity_id": "light.ok", "brightness": 10}),
        ("switch", "turn_off", {"entity_id": "switch.ok"}),
    ]
    # The main site's clock may be wrong, as long as it is wrong by a known amount.
    sharer.set_clock(time.time() - 3600)
    assert await send("light.ok", age=3600) is None
    await hass.async_stop(force=True)
    print(
        f"ok  {len(refused) + 5} forbidden commands refused, allowed ones carried out"
    )


asyncio.run(main())
