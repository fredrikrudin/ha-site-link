"""Remote site: send a still picture from a camera, only when asked."""

from __future__ import annotations

import asyncio
from base64 import b64encode
from collections.abc import Mapping
import io
import logging
import time
from typing import Any

from PIL import Image, ImageOps

from homeassistant.components.camera import async_get_image
from homeassistant.components.logbook import async_log_entry
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .channel import ChannelError, SecureChannel
from .const import (
    CONF_SAVE_DATA,
    DOMAIN,
    MAX_PICTURE,
    PICTURE_CHUNK,
    PICTURE_PAUSE,
    PICTURE_QUALITY,
    PICTURE_WIDTH,
    SAVING_PAUSE,
    SAVING_QUALITY,
    SAVING_WIDTH,
)
from .share import Sharer

_LOGGER = logging.getLogger(__name__)


def shrink(content: bytes, width: int, quality: int) -> bytes:
    """Make a picture small, and leave out everything but the picture.

    Cameras can add their position, serial number and more to a file.
    """
    with Image.open(io.BytesIO(content)) as image:
        image.draft("RGB", (width, width))
        picture = ImageOps.exif_transpose(image).convert("RGB")
    picture.thumbnail((width, width))
    picture.info.clear()
    out = io.BytesIO()
    picture.save(out, "JPEG", quality=quality, optimize=True)
    return out.getvalue()


class PictureSender:
    """Answers requests for pictures that arrive over one connection."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        channel: SecureChannel,
        sharer: Sharer,
    ) -> None:
        """Initialize."""
        self._hass = hass
        self._entry = entry
        self._channel = channel
        self._sharer = sharer
        self._last: dict[str, float] = {}
        self._tasks: set[asyncio.Task[None]] = set()

    @callback
    def handle(self, message: Mapping[str, Any]) -> None:
        """Take a picture without holding up the connection."""
        task = self._hass.async_create_task(self._answer(message))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    @callback
    def stop(self) -> None:
        """Stop what is still running."""
        for task in self._tasks:
            task.cancel()

    async def _answer(self, message: Mapping[str, Any]) -> None:
        request_id = message.get("id")
        try:
            error = await self._send(request_id, message.get("entity"))
            await self._channel.send("result", id=request_id, error=error)
        except ChannelError:
            pass

    async def _send(self, request_id: Any, entity_id: Any) -> str | None:
        """Send one picture. Returns why that failed, or None."""
        if not isinstance(entity_id, str) or not entity_id.startswith("camera."):
            return "not_allowed"
        if not self._sharer.is_shared(entity_id):
            return "not_allowed"
        saving = self._entry.options.get(CONF_SAVE_DATA, False)
        now = time.monotonic()
        pause = SAVING_PAUSE if saving else PICTURE_PAUSE
        if now - self._last.get(entity_id, -pause) < pause:
            return "too_soon"
        self._last[entity_id] = now

        size = (
            (SAVING_WIDTH, SAVING_QUALITY)
            if saving
            else (PICTURE_WIDTH, PICTURE_QUALITY)
        )
        try:
            image = await async_get_image(self._hass, entity_id, timeout=15)
            data = await self._hass.async_add_executor_job(shrink, image.content, *size)
        except (
            HomeAssistantError,
            OSError,
            ValueError,
            Image.DecompressionBombError,
        ) as err:
            _LOGGER.warning("No picture from %s: %s", entity_id, err)
            return "no_picture"
        if len(data) > MAX_PICTURE:
            return "no_picture"
        # The choice may have changed while the camera was busy.
        if not self._sharer.is_shared(entity_id):
            return "not_allowed"
        async_log_entry(
            self._hass,
            state.name if (state := self._hass.states.get(entity_id)) else entity_id,
            f"picture sent to {self._entry.title}",
            DOMAIN,
            entity_id,
        )
        for start in range(0, len(data), PICTURE_CHUNK):
            part = b64encode(data[start : start + PICTURE_CHUNK]).decode()
            await self._channel.send("picture", id=request_id, data=part)
        return None
