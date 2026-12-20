"""Still pictures from the cameras a remote site shares."""

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import (
    AddConfigEntryEntitiesCallback,
    async_get_current_platform,
)

from .const import DOMAIN
from .hub import Site
from .mirror import MirrorEntity
from .state import LinkState


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[LinkState],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add cameras when they are shared."""
    if isinstance(site := entry.runtime_data, Site):
        site.mirror.register_platform("camera", MirrorCamera, async_add_entities)
        async_get_current_platform().async_register_entity_service(
            "new_picture", None, "async_new_picture"
        )


class MirrorCamera(MirrorEntity, Camera):
    """The last picture from a camera at the remote site."""

    _attr_is_streaming = False

    def __init__(self, entry: ConfigEntry, platform: str, id_: str) -> None:
        """Initialize."""
        Camera.__init__(self)
        MirrorEntity.__init__(self, entry, platform, id_)

    @property
    def is_on(self) -> bool:
        """Return True, so that the last picture can be seen while offline."""
        return True

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        """Tell how old the picture is."""
        picture = self.site.pictures.get(self.remote_id)
        return {"picture_taken": picture.taken.isoformat()} if picture else None

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return the last picture. Other cards ask often, so it is seldom a new one."""
        await self.site.async_picture(self.remote_id)
        picture = self.site.pictures.get(self.remote_id)
        return picture.content if picture else None

    async def async_new_picture(self) -> None:
        """Get a new picture now."""
        if error := await self.site.async_picture(self.remote_id, new=True):
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key=error,
                translation_placeholders={"name": self.site.entry.title},
            )
