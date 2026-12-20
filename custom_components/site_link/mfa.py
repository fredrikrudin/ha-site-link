"""Approve something with a code from an authenticator app.

Home Assistant already keeps a register of authenticator apps: every user can turn
one on under Profile > Security. This only asks that register, so no secret is
stored here. It knows nothing about sites, and can be reused as it is.
"""

from __future__ import annotations

import time

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant

MODULE = "totp"
FREE_ATTEMPTS = 5
FIRST_LOCK = 900  # seconds, doubled for every further wrong code
LONGEST_LOCK = 86400
USED_FOR = 120  # longer than a code can be valid


async def async_can_approve(hass: HomeAssistant, user: User | None) -> bool:
    """Return if a user is an administrator with an authenticator app."""
    module = hass.auth.get_auth_mfa_module(MODULE)
    return bool(
        module
        and user
        and user.is_active
        and user.is_admin
        and not user.system_generated
        and await module.async_is_user_setup(user.id)
    )


async def async_approvers(hass: HomeAssistant) -> dict[str, str]:
    """Return the names of everyone who can approve, by user ID."""
    return {
        user.id: user.name or user.id
        for user in await hass.auth.async_get_users()
        if await async_can_approve(hass, user)
    }


class CodeChecker:
    """Checks codes, each only once, and slows down guessing."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize."""
        self._hass = hass
        self._failures: dict[str, int] = {}
        self._locked_until: dict[str, float] = {}
        self._used: dict[tuple[str, str], float] = {}

    async def async_check(self, user_id: str | None, code: object) -> str | None:
        """Return why a code is refused, or None if it is right."""
        user = await self._hass.auth.async_get_user(user_id) if user_id else None
        module = self._hass.auth.get_auth_mfa_module(MODULE)
        if not user or not module or not await async_can_approve(self._hass, user):
            return "manage_off"
        now = time.monotonic()
        if self._locked_until.get(user.id, 0) > now:
            return "locked"

        digits = "".join(c for c in str(code)[:20] if c in "0123456789")
        self._used = {key: end for key, end in self._used.items() if end > now}
        # Counted before the check, so that parallel guesses can't slip through.
        failures = self._failures[user.id] = self._failures.get(user.id, 0) + 1
        if failures >= FREE_ATTEMPTS:
            lock = min(FIRST_LOCK * 2 ** (failures - FREE_ATTEMPTS), LONGEST_LOCK)
            self._locked_until[user.id] = now + lock
        key = (user.id, digits)
        if len(digits) != 6 or key in self._used:
            return "wrong_code"
        self._used[key] = now + USED_FOR
        if not await module.async_validate(user.id, {"code": digits}):
            return "wrong_code"
        self._failures.pop(user.id, None)
        self._locked_until.pop(user.id, None)
        return None
