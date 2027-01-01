# Work log

What was done, why, and what is still unknown. Newest first.

## 2027-01-01: 1.5.1

**Changed**
- Tapping a site on the status card opens the Remote Site Monitor page, and so does the update symbol. An alert still opens its own sensor, since that is what it is about. The page is only for administrators, so others get the site's details, as before.

**Tested**
- In a dashboard: a tap on the status card opened the page.

## 2027-01-01: 1.5.0

**Added**
- `connection.md`, downloaded next to a pairing file: instructions for whoever is at the remote site. In the main site's language (Swedish or English), with the main site's name and address, whose code is needed and until when. It holds nothing the file doesn't, and not the package number or key.

**Changed**
- The remote site's status page shows **Reconnect now** only when it isn't connected. *Try again in* stays, to pause.

**Tested**
- `tests/e2e.py`: the instructions download next to the file, as Markdown named connection.md, with the right names and address and without the package number or key.

## 2027-01-01: 1.4.1

**Changed**
- The download link for a pairing file works for 2 hours instead of 10 minutes, so there is time to get it onto a USB stick or OneDrive. The file itself is valid for as many days as chosen, as before. The link is still random, works without signing in, and is forgotten when Home Assistant restarts.

## 2027-01-01: 1.4.0

**Added**
- Update a remote site from the main site. The remote site sends the updates its update entities have waiting, again when one changes. The main site can ask it to check for new ones, and to install one of them. On the status page: a list with versions and release notes, **Check for updates** and **Update…**, for administrators. A blue symbol with the number waiting on the status card.
- A setting on the remote site: Nothing, Show updates, or Show and install, and whether to ask for a code for every install.

**Decided**
- "MFA as an option": a checkbox, on by default when an approver is chosen. It can't be ticked without an approver, because then nobody could give a code.
- The main site only sends which entity to update and whether to make a backup, never a version. The remote site checks that the update is still waiting and can be installed. What the remote site sends is trimmed and checked on the main site, as the entity list is.
- The answer is sent before the install, which can take minutes and can restart the site. A failed install gives a notification at the remote site.
- Updates are not a warning, so they don't make a hidden status card show.

**Tested**
- `tests/e2e.py`: 46 steps, all passed, with template update entities at the remote site: off by default, shown only when allowed, no install in show mode, an update that can't be installed refused, wrong and missing codes, and an install with a code and a backup that really ran. Without an approver the code can't be asked for.
- In the browser: the list, the dialog and the setting. The dialog's backup checkbox ran into the code label, and an update that can't be installed from here had no reason shown. Both fixed.

## 2027-01-01: 1.3.0

**Added**
- Restart a remote site from the main site: Home Assistant, or the computer where the Supervisor can restart it. Off until the remote site turns it on, under Configure. On the main site: **Restart…** on the status page, for administrators, the action `site_link.restart`, and the websocket command `site_link/restart`.

**Decided**
- "Protected by MFA if enabled": if the remote site has an approver, every restart needs a new code from that authenticator app, checked at the remote site with the same lock as other changes. Without an approver no code is asked for, and the setting says plainly that any administrator on the main site can then restart the site.
- The remote site checks its configuration before it restarts Home Assistant, and refuses if there are errors. A restart that doesn't come back is the worst outcome for a site far away.
- The answer is sent before the restart, 2 seconds ahead, so the main site knows it was accepted. The main site shows *Restarting* until the site connects again.
- No button entity, because a button can't ask for a code.

**Tested**
- `tests/e2e.py`: 43 steps, all passed, then the log check was changed to allow the broken YAML that the test writes on purpose. New: off by default, no computer without the Supervisor, wrong and missing codes, a configuration with errors refused, a real restart of the remote Home Assistant with a code and back online, and no code asked for without an approver.
- In the browser: the setting on the remote site, the dialog on the main site, and a wrong code.

**Found while testing**
- The restart, started 2 seconds later, first ran in a worker thread, where it can't start anything, so nothing happened. It now runs in the event loop.
- Home Assistant no longer starts itself again: it exits with code 100 and leaves that to the Supervisor or a container's restart policy. The README says so. The test starts the remote site again itself.
- An unknown integration in the configuration is only a warning now, so the test uses YAML that can't be read.

## 2027-01-01: 1.2.0

**Changed**
- The status page has a switch **Show status** instead of the button *Hide connection test*. A choice made before is kept.

**Added**
- Connection history: seconds connected, paused and offline, and drops, per hour (31 days) and per day (400 days), kept by each site in `.storage/site_link.history.<entry>` (private). Shown as bars over 24 hours, 30 days or 12 months on the status page, and on `rsm-connection-card` with `history: true`.
- Save data on the status page and on `rsm-connection-card` with `save_data: true`: a switch on the remote site. The main site shows the setting, which it already got from the remote site.
- Save data automatically: on the remote site, Save data follows an entity in a chosen state, such as a locked door or a closed garage door. Only changes are acted on, so the switch can still be used by hand.

**Fixed**
- The remote site's settings menu showed a translation error instead of the main site's name. The name was never passed to the menu.

**Decided**
- The history is kept by the integration and not read from the recorder, which by default keeps 10 days. Hours when Home Assistant was not running are shown as unknown, not offline: nobody knows.
- Save data is set only on the remote site, as before. Letting the main site change it would be a new command from the main site, which by design needs the remote site's approval.
- One entity and one state is enough for most sites. More complex rules are left to automations, as the README shows.

**Tested**
- `tests/e2e.py`: 40 steps, all passed. New: history over a restart, the main site sees Save data, and Save data follows a lock, holds a change by hand and can be stopped.
- In the browser, Swedish and English: the status page with the switch on and off, the three ranges, Save data on both sites, and the settings steps.

## 2026-12-31: 1.1.0

**Added**
- `rsm-status-card`, a small card with symbols only: the site's icon, how it is connected, and alerts grouped by kind, such as a leak or smoke. It can hide itself while everything is OK (`hide_when_ok`), and the names can be turned off.

**Found while testing**
- Home Assistant takes a hidden card out of the page, so it never hears that a warning has started. The card sets `connectedWhileHidden`, as Home Assistant's own cards do.
- Edit mode starts after the card has drawn, so the card listens for it and shows again. Otherwise a hidden card could not be found to edit.

**Tested**
- In a dashboard on Home Assistant 2026.12.3: all OK, a leak, the site offline, back online, and edit mode on and off.

## 2026-12-31: 1.0.0

The first release. No changes to the code since 0.5.1, which works in daily use.

## 2026-12-21: 0.5.1

**Changed**
- After a wrong code, the import keeps the file, so only a new code is needed. An uploaded file can be read only once, so before this the file had to be chosen again.

**Added**
- The README explains the import step by step, with pictures from Home Assistant 2026.12.3.

**Tested**
- `tests/e2e.py`: 38 steps, all passed. New: a new code in the same wizard, without the file, after a wrong one.

## 2026-12-20: 0.5.0

**Added**
- Pairing with a file, for sites where nobody can be at both ends at once. The main site makes a file, and the remote site imports it.
- A code from the approver's authenticator app is needed both to make the file and to import it. The main site checks both.
- Withdrawing every unused file at once.

**Decided**
- The file is not encrypted. There is no second secret to encrypt it with that would not be on the same stick. Instead it holds nothing that works alone, so it can be kept on a USB stick, in OneDrive or in an e-mail.
- The file carries the main site's public key, so the remote site accepts only that main site. Pairing with a code instead trusts the certificate the first time.
- One file pairs one site, and five wrong codes make it unusable.

**Found and fixed while testing**
- A file that was already used gave a vague message instead of saying so.
- A normal link in the wizard was opened inside Home Assistant instead of downloading. It is now a download link that opens in a new tab, checked in a browser.

**Tested**
- `tests/e2e.py`: the whole route between two servers. Made with a wrong and a right code, downloaded without login, refused with a wrong code, a broken file, and a forged key, then paired. Used again and withdrawn, both refused.

## 2026-12-20: 0.4.2

**Added**
- "Don't rely on it for alarms, heating or frost protection." on the wizard's first step, the status page, and the site and connection cards. The cards can hide it with `warning: false`. The status page shows it once, not on every card.

## 2026-12-20: 0.4.1

**Added**
- "Without Nabu Casa" in the README: a VPN, Cloudflare Tunnel, or an own domain with a reverse proxy, with examples that pass on only `/api/site_link/`.

**Changed**
- The remote site accepts plain `http://` for Tailscale addresses (`100.64.0.0/10` and `*.ts.net`), not only for local ones.

**Not tested**
- The Cloudflare, Caddy and nginx examples have not been run. Only the address check was tested.

## 2026-12-20: documentation

**Added**
- "Before you start: a safe setup" in the README: Nabu Casa on the main site, MFA in Home Assistant for administrators on both sites, and how to avoid being locked out.

## 2026-12-20: 0.4.0

**Added**
- Still pictures from cameras at the remote site, sent only when someone asks.
- A switch, *Save data*, for smaller and fewer pictures on mobile data. An automation can use it when a site changes between broadband and 4G.
- A connection symbol on the cards. When a site is offline, the card says when it was last seen.

**Changed**
- The connection test has a card of its own. The status page shows it by default, and it can be hidden.
- The site cards say "Online" or "Offline". The text that counts seconds is only on the connection card.

**Decided**
- Cameras can only be added at the remote site itself. They are too sensitive for a code that passes through the main site.
- Pictures are made anew before they are sent, so that position, serial number and comments in the file stay at the remote site. The camera's own access key is never sent.
- No live video yet. It needs WebRTC, where our connection only sets up the call.

**Tested**
- `tests/e2e.py`: 35 steps between two local servers. New: a picture without hidden information, the pause between pictures, saving data, and that the picture is gone when the camera is no longer shared.
- The cards in Home Assistant 2026.12.3, online and offline, light and dark.

## 2026-12-20: 0.3.0

**Added**
- Live status on the cards and the status page, with "seen 4 s ago" that counts while you watch.
- Last seen, which is kept when Home Assistant restarts.
- "Test connection" at both sites, and the action `site_link.test`. It says what works and what is wrong, for example that the main site is not connected to Nabu Casa.
- A card for the connection only.
- The response time is now measured right after connecting, and shown at the main site too.

**Decided**
- The test from the remote site uses a connection of its own, so the one in use is not disturbed.
- A test that gets no answer closes the dead connection. A frozen site is then found in 10 seconds instead of 75.
- Live updates go straight to the browser and are not saved in the database, where they would add thousands of rows a day.

**Tested**
- `tests/e2e.py`: 32 steps between two local servers, all passed. New: the live status, the test from both sites, a frozen site, and last seen after a restart.
- The reasons for a failed connection, against small servers that fail in six different ways.
- The cards in Home Assistant 2026.12.3 while a site was turned off and on.

## 2026-12-20: 0.2.0

**Added**
- "Change what is shared" on the status page, at both sites: a searchable list with *Hidden*, *Show* and *Show and control*.
- Changes from the main site, for sites that are far away. Adding needs a code from an authenticator app, removing does not. Off until it is allowed at the remote site.
- A wizard step that asks about this while someone is still at the remote site.
- A notification and an event at the remote site for every change made from the main site.

**Changed**
- A change of what is shared, or of the icon, no longer drops the connection.

**Found and fixed**
- If the connection broke in the middle of the first list, the next list could contain leftovers from it.

**Decided**
- No register of our own for codes. Home Assistant already has one per user (Profile > Security), and it works for the whole of Home Assistant. `mfa.py` only asks it, adds single use and a lock against guessing, and knows nothing about sites, so it can be reused.
- The remote site checks the code. The main site only passes it on.
- Removing needs no code, because it only takes access away.

**Tested**
- `tests/codes.py` is new: single use, only administrators, and the lock, also with a thousand guesses at once.
- `tests/e2e.py`: 29 steps between two local servers, all passed.
- The editor and the wizard in Home Assistant 2026.12.3, light, dark and at phone width.

## 2026-12-20: 0.1.1

**Added**
- An icon for each remote site: `mdi:cabin-a-frame` by default, any other can be chosen in the wizard, under Configure on the main site, or per card.
- An icon for the integration itself, so the last wizard step no longer shows a broken image.
- Pictures of all nine wizard steps and of the cards, taken in Home Assistant 2026.12.3.
- MIT license, and this log.

**Tested**
- `tests/commands.py`: 17 forbidden commands refused.
- `tests/e2e.py`: 23 steps between two local servers, all passed. The icon choice is a new step.

## 2026-12-20: 0.1.0

**Added**
- Pairing: the remote site shows a code, which is entered on the main site.
- Encrypted connection from the remote site, with keys checked in both directions at every reconnect.
- Shared sensors, binary sensors, lights and switches, named `rsm_<site>_<entity>`.
- Control of lights, switches and plugs, approved one by one on the remote site.
- Status page, full card and mini card, in English and Swedish.
- "Reconnect now" and "Try again in" some hours.

**Found and fixed while testing**
- A command with an invalid time (`NaN`) got past the age check. It is now refused.
- The "ended the pairing" repair stayed after pairing again.

**Decided**
- No extra admin login before pairing. Home Assistant has no support for it, and only administrators can add integrations.
- The main site can't start a connection, so pause and reconnect belong to the remote site.
- Lights and switches that are shared but not approved become binary sensors, so there are no buttons that don't work.

## Still to do

- [ ] Run through Nabu Casa for several days. Note disconnects, the source address and how fast an outage is noticed.
- [ ] Test the wizard and the cards in the mobile apps.
- [ ] Consider live video with WebRTC. Check if the remote site can use the relay in the main site's Nabu Casa subscription.
- [ ] A dashboard button that makes a pairing file. It must still ask for a code.
- [ ] Watch for "OSError exception in shielded future" in the log of a remote site. It was seen once in three runs, with no visible effect. It looks like an address lookup in the aiohttp library that was cancelled, but the cause is not confirmed.
- [ ] Try pictures from real cameras, and over 4G. So far only a picture file has been used as a camera.
- [ ] Check what the test says when the main site is offline in Nabu Casa. The text for that is based on how the connection is expected to fail.
- [ ] Consider a code sent by the remote site to your phone, with a text saying exactly what changes. A hijacked main site could then not swap the change.
- [ ] Decide if every single change should need approval at the remote site, or if approving each device once is enough.
- [ ] Publish a GitHub release, so that HACS shows versions.
