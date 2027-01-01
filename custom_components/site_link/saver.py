"""Turn Save data on while an entity is in a chosen state, such as a locked door.

Only a change is acted on: whether the entity comes into the state or leaves it.
The switch can still be changed by hand, and stays so until the next change.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event

from .const import CONF_SAVE_DATA, CONF_SAVE_DATA_ENTITY, CONF_SAVE_DATA_STATE


class AutoSaver:
    """Follows one entity on the remote site and sets Save data from it."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Start following what the options say."""
        self._hass = hass
        self._entry = entry
        self._rule: tuple[str, str] | None = None
        self._stop = None
        self._match: bool | None = None
        self.update()

    @callback
    def update(self) -> None:
        """Follow a new entity or state, if they were changed."""
        options = self._entry.options
        entity, state = (
            options.get(CONF_SAVE_DATA_ENTITY),
            options.get(CONF_SAVE_DATA_STATE),
        )
        rule = (entity, str(state)) if entity and state not in (None, "") else None
        if rule == self._rule:
            return  # Save data itself changed, by hand or by us
        self.stop()
        self._rule = rule
        if rule:
            self._stop = async_track_state_change_event(
                self._hass, [rule[0]], self._changed
            )
            self._apply(self._hass.states.get(rule[0]))

    @callback
    def stop(self) -> None:
        """Stop following."""
        if self._stop:
            self._stop()
        self._stop = None
        self._match = None

    @callback
    def _changed(self, event: Event[EventStateChangedData]) -> None:
        self._apply(event.data["new_state"])

    @callback
    def _apply(self, state) -> None:
        if not self._rule or state is None:
            return
        if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return  # Not knowing is no reason to change anything
        match = state.state == self._rule[1]
        if match == self._match:
            return
        self._match = match
        if self._entry.options.get(CONF_SAVE_DATA, False) != match:
            self._hass.config_entries.async_update_entry(
                self._entry, options={**self._entry.options, CONF_SAVE_DATA: match}
            )
