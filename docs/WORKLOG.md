# Work log

What was done, why, and what is still unknown. Newest first.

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
- [ ] Decide if every single change should need approval at the remote site, or if approving each device once is enough.
- [ ] Publish a GitHub release, so that HACS shows versions.
