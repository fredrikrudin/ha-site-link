"""Codes from an authenticator app: each works once, and guessing is slowed down.

Usage, in an environment with homeassistant installed:
    python tests/codes.py
"""

import asyncio
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from custom_components.site_link import mfa


def user(user_id: str, **changes) -> SimpleNamespace:
    values = {"is_active": True, "is_admin": True, "system_generated": False}
    return SimpleNamespace(id=user_id, name=user_id, **{**values, **changes})


class Module:
    """Accepts the codes in valid."""

    valid = frozenset({"111111", "222222", "333333"})

    async def async_is_user_setup(self, user_id: str) -> bool:
        return user_id != "no_app"

    async def async_validate(self, user_id: str, data: dict) -> bool:
        await asyncio.sleep(0)
        return data["code"] in self.valid


async def main() -> None:
    users = {
        u.id: u
        for u in (
            user("ann"),
            user("bob"),
            user("guest", is_admin=False),
            user("old", is_active=False),
            user("system", system_generated=True),
            user("no_app"),
        )
    }

    async def get_user(user_id: str):
        return users.get(user_id)

    async def get_users():
        return list(users.values())

    module = Module()
    hass = SimpleNamespace(
        auth=SimpleNamespace(
            async_get_user=get_user,
            async_get_users=get_users,
            get_auth_mfa_module=lambda _id: module,
        )
    )
    assert set(await mfa.async_approvers(hass)) == {"ann", "bob"}

    now = 1000.0
    with patch.object(mfa.time, "monotonic", lambda: now):
        checker = mfa.CodeChecker(hass)
        for other in ("guest", "old", "system", "no_app", "nobody", None):
            assert await checker.async_check(other, "111111") == "manage_off"

        assert await checker.async_check("ann", "111 111") is None
        assert await checker.async_check("ann", "111111") == "wrong_code"
        assert await checker.async_check("ann", "222222") is None
        for junk in (None, "", "abc", [], {"code": 1}, "1" * 50, "\u0661" * 6):
            mfa_error = await mfa.CodeChecker(hass).async_check("ann", junk)
            assert mfa_error == "wrong_code", junk
        both = await asyncio.gather(
            *(checker.async_check("ann", "333333") for _ in range(2))
        )
        assert sorted(both, key=str) == [None, "wrong_code"]

        checker = mfa.CodeChecker(hass)
        for _ in range(mfa.FREE_ATTEMPTS):
            assert await checker.async_check("ann", "999999") == "wrong_code"
        assert await checker.async_check("ann", "111111") == "locked"
        assert await checker.async_check("bob", "111111") is None
        now += mfa.FIRST_LOCK + 1
        assert await checker.async_check("ann", "999999") == "wrong_code"
        now += mfa.FIRST_LOCK + 1
        assert await checker.async_check("ann", "111111") == "locked"
        now += mfa.FIRST_LOCK
        assert await checker.async_check("ann", "111111") is None

        # A thousand guesses at once get no more tries than one at a time.
        checker, tried = mfa.CodeChecker(hass), []
        validate = module.async_validate

        async def counting(user_id, data):
            tried.append(data["code"])
            return await validate(user_id, data)

        module.async_validate = counting
        await asyncio.gather(
            *(checker.async_check("ann", f"{n:06}") for n in range(1000))
        )
        assert len(tried) == mfa.FREE_ATTEMPTS
    print("ok  codes work once, only for administrators, and guessing locks")


asyncio.run(main())
