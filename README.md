# Remote Site Monitor

Follow a remote Home Assistant (a cabin, a boat, a caravan) from your main one, and control the lights, switches and plugs you approve.

> **0.1, a prototype.** Tested between two local Home Assistant 2026.12 servers, not yet through Nabu Casa. Don't rely on it for alarms, heating or frost protection.

Only the main site must be reachable, for example through Nabu Casa. The remote site connects out over port 443, so it needs no open ports, VPN or subscription.

![Status page on the main site, on a paused remote site, and on a phone](docs/preview.png)

## Install

On **both** sites:

1. HACS > ⋮ > Custom repositories > `https://github.com/fredrikrudin/ha-site-link`, type *Integration*. Or copy `custom_components/site_link` to your `config/custom_components`.
2. Restart Home Assistant.

## Pair

1. **Main site:** Settings > Devices & services > Add integration > Remote Site Monitor > *Main site*. It shows an address.
2. **Remote site:** add the same integration > *Remote site*, and enter the address. It shows a code.
3. **Main site:** enter the code and approve the site.
4. **Remote site:** choose what to show, and what to approve for control.

Reload the browser once after pairing, so that it finds the cards.

## Entities

Everything from a remote site starts with `rsm_` and the name of the site, for example `sensor.rsm_cabin_indoor`.

| At the remote site | On the main site |
|---|---|
| Sensor, binary sensor | The same |
| Light, switch or plug, **approved for control** | Light or switch you can control |
| Light, switch or plug, only shown | Binary sensor, on or off |

When the connection is lost, they become *unavailable*. An old value is never shown as if it were current.

Change the choices on the remote site: Settings > Devices & services > Remote Site Monitor > Configure.

## Status page and cards

**Remote Site Monitor** in the sidebar (administrators only) shows every site, the last 24 hours and connection details.

```yaml
type: custom:rsm-site-card        # status, sensors and controls
entity: binary_sensor.rsm_cabin_online
confirm: true                     # ask before turning something on or off
details: false                    # show connection details
hide: []                          # entities to leave out
```

```yaml
type: custom:rsm-site-mini-card   # one line
entity: binary_sensor.rsm_cabin_online
show: [sensor.rsm_cabin_indoor]
```

`confirm` is a question in the card. It is not a lock: other cards and automations can use the same entities without it.

## Reconnect

A lost connection is retried by itself, after 2 seconds at first and at most about 6 minutes. On the remote site's status page you can also choose **Reconnect now** or **Try again in** some hours. The main site then shows *Paused until*, not *Connection lost*.

| Action | Where | |
|---|---|---|
| `site_link.reconnect` | Both | On the main site only while connected, because it can't call the remote site |
| `site_link.pause` | Remote | `hours`, 0.25 to 168. A restart ends the pause |

A pause also stops monitoring and control from the main site, and only someone at the remote site can end it early.

## Alert when a site goes offline

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.rsm_cabin_online
    to: "off"
    for: "00:05:00"
conditions:
  - condition: not
    conditions:
      - condition: state
        entity_id: sensor.rsm_cabin_status
        state: paused
actions:
  - action: notify.notify
    data:
      message: Lost contact with the cabin. The power, the internet or Nabu Casa may be down.
```

## Security

- **Pairing** is possible only while the wizard is open, for at most 5 minutes. The code is entered on the main site, so nobody can guess it from the internet. Five wrong codes close the window.
- **Every connection** is authenticated in both directions with keys exchanged while pairing (Noise protocol, inside TLS). A new address needs no new pairing, and another server at the old address is refused.
- **The remote site decides.** It checks every command against its own approved list. Only on, off, brightness and color are possible, and commands older than 15 seconds are refused.
- **Revoke** a site by deleting it on the main site. A remote site that was removed or copied shows up under Repairs.
- **The first pairing** relies on TLS and on you checking the name shown. Plain `http://` is accepted only for local addresses, for testing.
- **Backups contain the site's private key.** Encrypt them. If one leaks, delete `.storage/site_link.identity` while Home Assistant is stopped, and pair again.
- **An administrator on the main site** can use everything you approved. Don't approve anything that is dangerous to switch on when nobody is there.

## Test

With `homeassistant` and `noiseprotocol` installed:

```sh
python tests/commands.py   # commands that must be refused
python tests/e2e.py        # two real servers, about 3 minutes
```
