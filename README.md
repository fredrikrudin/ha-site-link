# Remote Site Monitor

Follow a remote Home Assistant (a cabin, a boat, a caravan) from your main one, and control the lights, switches and plugs you approve.

> **Version 1.5.1.** Don't rely on it for alarms, heating or frost protection.

Only the main site must be reachable, for example through Nabu Casa. The remote site connects out over port 443, so it needs no open ports, VPN or subscription.

![Status page on the main site, on a paused remote site, and on a phone](docs/preview.png)

## Before you start: a safe setup

Remote Site Monitor relies on two things it does not provide itself. Set them up first.

| | Needed for | Where |
|---|---|---|
| **Nabu Casa** (Home Assistant Cloud), or [another way](#without-nabu-casa) | The main site, so that remote sites can reach it | Main site: Settings > Home Assistant Cloud > Remote access |
| **Multi-factor authentication (MFA)** | Every administrator, on both sites | Each user's Profile > Security > Multi-factor authentication |

### Nabu Casa on the main site

The remote site connects out to the main site, so only the main site has to be reachable. Nabu Casa is the recommended way:

- **No open ports** in the router, and it works behind 4G and CGNAT.
- **A valid certificate** that renews itself. Remote Site Monitor refuses addresses without one, except local addresses for testing.
- **Encrypted all the way.** Nabu Casa passes the traffic on without being able to read it.

The remote site needs no subscription, only outgoing internet access.

You can also do without it. See [Without Nabu Casa](#without-nabu-casa).

**Nabu Casa makes the login page of the main site reachable from the whole internet**, also when Remote Site Monitor is not used. That is why MFA matters.

### Without Nabu Casa

Only the main site must be reachable, and only `/api/site_link/` is needed. Choose one way:

| | Open port | Nabu Casa or another company can read the traffic | Work |
|---|---|---|---|
| **A. VPN** (Tailscale or WireGuard) | No | No | Small |
| **B. Cloudflare Tunnel** | No | Only the outer layer | Medium |
| **C. Own domain and reverse proxy** | 443 | No | Most |

Whichever you choose, everything Remote Site Monitor sends is also encrypted between the two sites, and both sites check each other's keys. Not even a proxy that can read the outer layer sees codes, values or pictures.

**Avoid opening port 8123 in the router.** It exposes all of Home Assistant, without a certificate.

#### A. VPN

Nothing is reachable from the internet. Both sites must stay connected to the VPN.

1. Install Tailscale (an add-on in Home Assistant) or WireGuard on both sites, in the same network.
2. On the remote site, enter the main site's VPN address in the wizard instead of the one shown, for example `http://100.101.102.103:8123` or `http://home.tail1234.ts.net:8123`.

Plain `http://` is accepted for VPN and local addresses only. With Tailscale you can also turn on HTTPS for the `ts.net` name.

#### B. Cloudflare Tunnel

No open port, and it works behind CGNAT. Cloudflare decrypts the outer TLS layer, but not what Remote Site Monitor encrypts inside it.

1. Install `cloudflared` (an add-on in Home Assistant) and connect it to a domain in Cloudflare.
2. Pass on only Remote Site Monitor:

```yaml
ingress:
  - hostname: ha.example.com
    path: ^/api/site_link/
    service: http://192.168.1.10:8123
  - service: http_status:404
```

3. Let Home Assistant trust the tunnel (see the last step under C).
4. Set the main site's address under Settings > System > Network > Home Assistant URL > Internet, for example `https://ha.example.com`. The wizard shows it.

#### C. Own domain and reverse proxy

You need a domain or a free DNS name (such as DuckDNS) that points to your router, port 443 forwarded to the proxy, and a certificate. Caddy fetches one by itself:

```caddy
ha.example.com {
	handle /api/site_link/* {
		reverse_proxy 192.168.1.10:8123
	}
	handle {
		respond 404
	}
}
```

With nginx, also pass on the WebSocket headers:

```nginx
location /api/site_link/ {
    proxy_pass http://192.168.1.10:8123;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
}
```

Then, for both B and C, let Home Assistant on the main site trust the proxy in `configuration.yaml`, and restart:

```yaml
http:
  use_x_forwarded_for: true
  trusted_proxies:
    - 192.168.1.20      # the proxy, or the tunnel add-on's network
```

Without it, Home Assistant refuses the requests. Set the address as in step 4 under B.

With B and C, only Remote Site Monitor is reachable at that address, so the Home Assistant app can't use it. That is the point: the login page stays private.

#### Check it

On the main site, open **Remote Site Monitor > Connection test** once a site is paired. *This site's own address answers* should be green.

### MFA in Home Assistant

Home Assistant has a built-in authenticator, which works with any app that shows 6-digit codes, such as Microsoft Authenticator, Google Authenticator, 1Password or Bitwarden. It is turned on per user.

1. Open your **Profile** (your name at the bottom of the sidebar) > **Security**.
2. Under **Multi-factor authentication modules**, turn on **Authenticator app**.
3. Scan the QR code with the app, and enter a code to confirm.

From then on, logging in to that user asks for a code after the password.

**On the main site,** turn it on for every administrator. Anyone who can log in there as an administrator can use everything your remote sites have approved.

**On the remote site,** turn it on for the user who will approve changes from the main site. Without it, what is shared can only be changed at the remote site itself. Do it before you leave a site that is far away, and check that its clock is right, since codes depend on the time.

The same register protects both the user's login and the changes. Remote Site Monitor stores no secrets of its own for this.

**Keep the recovery option.** If you lose the phone with the app, you can no longer log in as that user. Keep a second administrator without MFA that is only used locally, or save the app's backup, so that you can't be locked out of a site that is far away.

## Install

On **both** sites:

1. HACS > ⋮ > Custom repositories > `https://github.com/fredrikrudin/ha-site-link`, type *Integration*. Or copy `custom_components/site_link` to your `config/custom_components`.
2. Restart Home Assistant.

## Pair

Settings > Devices & services > Add integration > **Remote Site Monitor**. Start on the main site, then do the same on the remote site.

| 1. Both: choose the role | 2. Main: shows its address | 3. Remote: enter the address |
|---|---|---|
| <img src="docs/wizard/1-choose-role.png" width="250" alt="Both: choose the role"> | <img src="docs/wizard/2-main-address.png" width="250" alt="Main: shows its address"> | <img src="docs/wizard/3-remote-address.png" width="250" alt="Remote: enter the address"> |

| 4. Remote: shows a code | 5. Main: enter the code | 6. Main: approve, choose an icon |
|---|---|---|
| <img src="docs/wizard/4-remote-code.png" width="250" alt="Remote: shows a code"> | <img src="docs/wizard/5-main-code.png" width="250" alt="Main: enter the code"> | <img src="docs/wizard/6-main-approve.png" width="250" alt="Main: approve, choose an icon"> |

| 7. Remote: choose what to share | 8. Remote: allow changes later | 9 and 10. Done |
|---|---|---|
| <img src="docs/wizard/7-remote-share.png" width="250" alt="Remote: choose what to share"> | <img src="docs/wizard/8-remote-later.png" width="250" alt="Remote: allow changes later"> | <img src="docs/wizard/10-main-done.png" width="250" alt="Done"> |

The pictures show a local test address. Yours will be your Nabu Casa address.

Reload the browser once after pairing, so that it finds the cards.

## Pair with a file instead

If nobody can be at both sites at once, the main site can make a pairing file. Take it to the remote site on a USB stick, keep it in OneDrive, or send it by e-mail.

1. **Main site:** Add integration > Remote Site Monitor > *Main site: make a pairing file*. Choose whose authenticator app must approve it, how many days it is valid (1 to 30), and enter a code from that app. Download the file, and `connection.md` next to it: instructions for whoever is at the remote site, in the main site's language, with the main site's name and address, whose code is needed and until when the file works. It holds nothing the file doesn't. The download links work for 2 hours. It needs no sign-in, so don't share it: the file holds no secret, but it is one of the two things needed to pair.
2. **Remote site:** import the file, as below.

![Making a pairing file on the main site](docs/package.png)

### Import the file on the remote site

Nobody needs to be at the main site, but it must be online and reachable. The remote site needs internet access, and you need a browser connected to it, for example a laptop on the site's own network.

1. Install Remote Site Monitor and restart Home Assistant.
2. Settings > Devices & services > Add integration > Remote Site Monitor > **Remote site: import a pairing file**.
3. Fill in:
   - **Pairing file:** the `.rsm` file. It is uploaded from the device whose browser you use, so the USB stick goes in that laptop, not in the Home Assistant box. On a phone, the file picker can usually take it straight from OneDrive.
   - **Name of this site:** for example *Cabin*.
   - **Code from the authenticator app:** from the app named when the file was made. It must be a **new** code, not the one used to make the file. Wait for the next one if needed.
4. Choose what to share, and whether the main site may ask for changes later with a code.

| 1. Choose the file and enter a code | 2. A wrong code keeps the file | 3. Choose what to share | 4. Done |
|---|---|---|---|
| <img src="docs/import/2-filled.png" width="190" alt="The form with the file chosen and a code"> | <img src="docs/import/3-wrong.png" width="190" alt="The main site did not accept the code"> | <img src="docs/import/4-share.png" width="190" alt="Choose what Home can see"> | <img src="docs/import/6-done.png" width="190" alt="The site is added"> |

**What happens when you press Next:**

1. The remote site checks that it is a pairing file, from the same version, and not expired.
2. It connects out to the address in the file, and checks that the main site's key is the one in the file. Another server at that address is refused.
3. It sends the package number, the code and its name, encrypted.
4. The main site checks that the file has not been used, withdrawn or expired, and that the code is right.
5. If all is right, the main site adds the site and marks the file as used. If not, the wizard says why: a wrong code, a file that was already used, or a main site that can't be reached.

Good to know:

- The main site checks the code, so **the main site's clock** must be right.
- After a wrong code the file is kept, so enter the next code. Five wrong codes make the file unusable.
- The file can be deleted afterwards. It works only once.
- If you close the wizard after the main site has approved, but before you have chosen what to share, the remote site tells the main site that it was cancelled.

### Why the file can be stored anywhere


- **It holds nothing that works alone:** the main site's address, its public key, a package number, the approver's name and when it expires. No passwords, private keys or tokens.
- **A code is needed twice**, from the same authenticator app: to make the file and to use it. The main site checks both.
- **It works once.** It expires after the days you chose, five wrong codes make it unusable, and *Main site: withdraw unused pairing files* stops all of them at once.
- **It is safer than pairing with a code.** The file carries the main site's key, so the remote site accepts only your real main site, even if someone took over its address.

The approver must be an administrator on the main site with an authenticator app turned on. Every use with a wrong code is shown as a notification on the main site.

## Entities

Everything from a remote site starts with `rsm_` and the name of the site, for example `sensor.rsm_cabin_indoor`.

| At the remote site | On the main site |
|---|---|
| Sensor, binary sensor | The same |
| Camera | Camera with still pictures |
| Light, switch or plug, **approved for control** | Light or switch you can control |
| Light, switch or plug, only shown | Binary sensor, on or off |

When the connection is lost, they become *unavailable*. An old value is never shown as if it were current.

## Change what is shared

Open **Remote Site Monitor** in the sidebar and choose **Change what is shared**.

| Where | Add, or allow control | Remove |
|---|---|---|
| At the remote site | No code | No code |
| From the main site | A code from your authenticator app | No code |

| What is shared now | Everything that can be shared |
|---|---|
| <img src="docs/editor-now.png" width="380" alt="List with remove buttons, and a field for the code"> | <img src="docs/editor-list.png" width="380" alt="Searchable list with hidden, show, or show and control"> |

Changes from the main site are off until you allow them. **If the site is far away, do it before you leave:**

1. On the remote site, as an administrator: Profile > Security > Multi-factor authentication > turn on the authenticator app.
2. Settings > Devices & services > Remote Site Monitor > Configure > *Changes from the main site, with a code*. Choose the user and enter a code to test it.

It uses Home Assistant's own authenticator register, so the same code also protects that user's login. The clock on the remote site must be right. Every change from the main site is shown as a notification there, and fires the event `site_link_sharing_changed`.

## Status page and cards

![The full card and the mini card, online and offline](docs/cards.png)

**Remote Site Monitor** in the sidebar (administrators only) shows every site, the last 24 hours and connection details.

```yaml
type: custom:rsm-site-card        # status, sensors, controls and cameras
entity: binary_sensor.rsm_cabin_online
icon: mdi:sail-boat               # instead of the icon chosen for the site
warning: true                     # the note about alarms, heating and frost protection
confirm: true                     # ask before turning something on or off
details: false                    # show connection details
hide: []                          # entities to leave out
```

```yaml
type: custom:rsm-site-mini-card   # one line
entity: binary_sensor.rsm_cabin_online
show: [sensor.rsm_cabin_indoor]
```

```yaml
type: custom:rsm-status-card      # symbols only, for many sites
entities: []                      # empty: every site
hide_when_ok: true                # show only when something is wrong
names: true                       # the site's name beside its icon
```

```yaml
type: custom:rsm-connection-card  # live status, last seen and a test
entity: binary_sensor.rsm_cabin_online
```

Each site has an icon, a cabin by default. Change it on the main site: Settings > Devices & services > Remote Site Monitor > Configure.

`confirm` is a question in the card. It is not a lock: other cards and automations can use the same entities without it.

### Status card

![The status card: all OK, a water leak, and the site offline. The lower card is hidden while all is OK.](docs/status-card.png)

The status card shows one line of symbols per site: the site's icon, then how it is connected, then any alert. Tap the site, or the update symbol, to open the Remote Site Monitor page. Tap an alert to see that sensor. The page is for administrators, so for others a tap on the site shows its details instead.

| Symbol | Means |
|---|---|
| `mdi:check-circle` (green) | Connected |
| `mdi:lan-pending` (amber) | Connecting |
| `mdi:pause-circle` (amber) | Paused |
| `mdi:lan-disconnect` (red) | Offline, or waiting for the remote site |
| `mdi:link-off` (red) | The pairing was removed |
| `mdi:water-alert`, `mdi:smoke-detector-alert` and more (red) | An alert from a shared sensor, such as a leak or smoke. A number shows how many. |

With `hide_when_ok: true` the card takes no room while every site is connected and no alert is on. It comes back by itself when one is. In edit mode it always shows, so it can be found.

A hidden card cannot tell you that Home Assistant itself has stopped. For that, use the alert in [Alert when a site goes offline](#alert-when-a-site-goes-offline), and something outside Home Assistant.

The symbol to the right on a card shows if the site is online. When it is offline, the card says when it was last seen.

## Cameras

A remote site can share still pictures from its cameras.

- A card gets one picture when it opens, and a new one when you press **New picture**. It never fetches pictures by itself after that.
- Other cards that show the camera get a new picture at most every 5 minutes. In automations, use the action `site_link.new_picture`.
- Pictures are at most 1280 pixels wide, usually 100 to 300 kB. Everything but the picture itself is left out, such as position and serial number.
- When the site is offline you see the last picture, with the time it was taken. Pictures are kept in memory only, and are gone after a restart of the main site.
- **Cameras can only be added at the remote site**, not with a code from the main site. They can be removed from both. Every picture sent is noted in the activity log of the remote site.

**On mobile data:** turn on the switch *Save data* at the remote site. Pictures are then 640 pixels wide, usually 20 to 60 kB, at least 30 seconds apart, and other cards get a new one at most every hour. The switch is also on the status page, under **Show status**. The main site's status page shows if it is on, but can't change it.

### Save data automatically

![The remote site's settings: choose an entity, then the state in which data is saved](docs/save-data-auto.png)

Save data can follow an entity at the remote site, for example while the door is locked or the garage door is closed, when nobody is there to look. On the remote site: Settings > Devices & services > Remote Site Monitor > Configure > **Save data automatically**. Choose the entity, then the state.

- Save data is turned on when the entity comes into that state, and off when it leaves it. When the rule is saved, it follows the entity's state at once.
- The switch still works by hand. What you set holds until the entity changes again.
- *Unavailable* and *unknown* change nothing.
- The status page says which entity it follows.
- The main site sees when Save data is on. If it follows a lock, the main site can tell when the door is locked.
- Leave the entity empty to stop.

For a rule of more than one entity, use an automation instead. If the site has both broadband and 4G:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.router_on_mobile_data   # your router's own sensor
actions:
  - action: switch.turn_{{ trigger.to_state.state }}
    target:
      entity_id: switch.rsm_home_save_data
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.state in ['on', 'off'] }}"
```

Live video is not supported.

## Connection status and test

![A test that works, and a test that shows what is wrong](docs/status.png)

The test has a card of its own, `rsm-connection-card`. On the status page, **Show status** shows it for every site, with the connection history and Save data. The switch is remembered in the browser you use.

```yaml
type: custom:rsm-connection-card
entity: binary_sensor.rsm_cabin_online
history: true      # the connection history instead of the 24-hour strip
save_data: true    # Save data: a switch on the remote site, the setting on the main site
```

### Connection history

![The status page with Show status on: the connection test, the history and Save data. The history in this picture is made up.](docs/status-page.png)

![The same history over 30 days and 12 months. Made up for the picture.](docs/history-ranges.png)

Each bar shows how much of an hour, a day or a month the connection was up: green connected, amber paused, red offline. Hover over a bar for the times. Below the bars: how much of the known time it was connected, and how often it dropped.

- Both sites keep their own history, per hour for 31 days and per day for 400 days. It is kept by the integration, not by the recorder, so it lasts longer than Home Assistant's own history.
- Time when Home Assistant was not running is not counted. It shows as grey, *unknown*, not as offline.
- The history starts when you install this version. A new site shows mostly grey at first.
- It is removed with the site. In automations, use the websocket command `site_link/history`.

- **Live** means that the other site was heard from in the last 80 seconds. They talk at least every 30 seconds. The text counts the seconds while you watch.
- **Last seen** is kept when Home Assistant restarts. After a power cut it can be up to 15 minutes too old.
- **Test connection** goes through the connection step by step and says what is wrong. It can be used from both sites, by administrators.

| | The test checks |
|---|---|
| Remote site | The main site's address, that it really is your main site, the pairing, the response time, the clocks, and that the connection is up |
| Main site | That the remote site answers, the response time, the clocks, how much it shares, and that this site's own address answers |

The main site can't call a remote site that is offline. It then says when the site was last seen, and checks its own side. A test from the remote site uses a connection of its own, so the one in use is not disturbed. If the test works while the site is waiting for its next attempt, it reconnects at once.

In automations, use the action `site_link.test`. It returns `ok` and a list of `steps`.

## Reconnect

A lost connection is retried by itself, after 2 seconds at first and at most about 6 minutes. On the remote site's status page you can also choose **Reconnect now**, shown only when it isn't connected, or **Try again in** some hours. The main site then shows *Paused until*, not *Connection lost*.

| Action | Where | |
|---|---|---|
| `site_link.reconnect` | Both | On the main site only while connected, because it can't call the remote site |
| `site_link.test` | Both | Returns the result of a test |
| `site_link.new_picture` | Main | Gets a new picture from a camera |
| `site_link.pause` | Remote | `hours`, 0.25 to 168. A restart ends the pause |
| `site_link.restart` | Main | Restarts a remote site that allows it. See [Restart a remote site](#restart-a-remote-site) |

A pause also stops monitoring and control from the main site, and only someone at the remote site can end it early.

## Restart a remote site

A site far away can be restarted from the main site: Home Assistant, or the computer it runs on. It is off until the remote site turns it on.

![Left: Restart on the main site, with a code. Right: the setting on the remote site.](docs/restart.png)

**On the remote site:** Settings > Devices & services > Remote Site Monitor > Configure > **Restart from “Home”**. Choose *Nothing*, *Home Assistant*, or *Home Assistant or the computer*. The computer can only be chosen where the Supervisor can restart it (Home Assistant OS and Supervised).

**On the main site:** the status page, with **Show status** on, has **Restart…** for every site that allows it. Only administrators see it.

- **With a code when MFA is on.** If the remote site has chosen whose authenticator app approves changes (*Changes from “Home”, with a code*), every restart needs a new code from that app, checked at the remote site. Codes work once, and five wrong ones lock it, as for other changes.
- **Without an approver, no code is asked for.** Any administrator on the main site can then restart the remote site. The setting says so.
- Before it restarts Home Assistant, the remote site checks its configuration. With errors it refuses, so that a mistake can't leave the site without Home Assistant.
- The remote site gets a notification for every restart, and for every wrong code. It also fires the event `site_link_restart`.
- The main site shows *Restarting* until the site connects again.
- Home Assistant comes back by itself on Home Assistant OS and Supervised, and in a container started with a restart policy such as `--restart=unless-stopped`. A Core install needs a service manager that starts it again, as for Home Assistant's own **Restart**.

In automations, use the action `site_link.restart`, with `target` (`core` or `host`) and `code` if the remote site asks for one.

## Update a remote site

The main site can see which updates are waiting at a remote site, ask it to check for new ones, and install them. It is off until the remote site turns it on.

![Left: the updates of a remote site on the main site. Middle: installing one, with a backup and a code. Right: the setting on the remote site.](docs/updates.png)

**On the remote site:** Settings > Devices & services > Remote Site Monitor > Configure > **Updates from “Home”**. Choose *Nothing*, *Show updates*, or *Show and install updates*, and whether to **ask for a code for every install**.

**On the main site:** the status page, with **Show status** on, lists the updates for every site that shows them: what it is, the version now and the new one, and a link to the release notes. Administrators also get **Check for updates** and **Update…**. The status card shows a blue `mdi:package-up` with the number waiting. It never makes a hidden card show.

- Everything with an update entity at the remote site is listed: Home Assistant Core, the operating system, add-ons, and integrations from HACS, Remote Site Monitor too.
- The main site can only choose from that list, and only the latest version. The remote site checks again that the update is waiting before it installs.
- **With a code:** every install needs a new code from the authenticator app of the person chosen under *Changes from “Home”, with a code*. Codes work once, and five wrong ones lock it. The code can only be asked for when someone is chosen.
- **Without a code**, any administrator on the main site can install updates there.
- Where the update can make one, a backup is made first, unless you untick it.
- The remote site gets a notification for every install, and for every wrong code. It also fires the event `site_link_update`.
- Updates of Home Assistant, the operating system and some integrations restart the remote site. It comes back as after [a restart](#restart-a-remote-site). If an integration from HACS asks for a restart afterwards, use **Restart…**.
- In automations, the online sensor on the main site has `update_count`, for example to send a notification when it is above 0.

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
- **Nabu Casa and MFA** are part of a safe setup. See [Before you start](#before-you-start-a-safe-setup).
- **Changes from the main site** are checked by the remote site against its own authenticator register. One code gives one change and works once. After five wrong codes there is a lock of 15 minutes, which doubles up to a day.
- **Enter codes only on a main site you trust.** If it were hijacked, it could use the code you type for another change than the one you chose, or together with your password to log in to the remote site while the code is valid.
- **Updates** are off until the remote site allows them. The main site can only choose from the updates the remote site lists, and only the latest version. A code can be asked for every install.
- **Restarts** are off until the remote site allows them. With an approver chosen, each one needs a code checked at the remote site. Without one, any administrator on the main site can restart it.
- **Revoke** a site by deleting it on the main site. A remote site that was removed or copied shows up under Repairs.
- **The first pairing** relies on TLS and on you checking the name shown. Plain `http://` is accepted only for local addresses, for testing.
- **Backups contain the site's private key.** Encrypt them. If one leaks, delete `.storage/site_link.identity` while Home Assistant is stopped, and pair again.
- **An administrator on the main site** can use everything you approved. Don't approve anything that is dangerous to switch on when nobody is there.

## Test

With `homeassistant` and `noiseprotocol` installed:

```sh
python tests/commands.py   # commands that must be refused
python tests/codes.py      # codes from an authenticator app
python tests/e2e.py        # two real servers, about 8 minutes
```

## More

- [Work log](docs/WORKLOG.md): what was done, why, and what is left
- [MIT license](LICENSE)
