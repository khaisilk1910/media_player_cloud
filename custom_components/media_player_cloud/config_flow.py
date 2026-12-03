"""GUI setup and option flows for output speakers."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import config_validation as cv
from homeassistant.const import CONF_NAME

from .const import DEFAULT_NAME, DEFAULT_SCAN_MINUTES, DOMAIN, MAX_SCAN_MINUTES, MIN_SCAN_MINUTES


def _speakers(hass):
    """Only show currently known media_player entities, not our own proxy."""
    return {
        state.entity_id: f"{state.name or state.entity_id} ({state.entity_id})"
        for state in hass.states.async_all("media_player")
        if not state.entity_id.startswith("media_player.media_player_cloud")
    }


class MediaPlayerCloudConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            await self.async_set_unique_id("media_player_cloud_main")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=user_input[CONF_NAME], data=user_input)
        speakers = _speakers(self.hass)
        schema = vol.Schema({
            vol.Required(CONF_NAME, default=DEFAULT_NAME): cv.string,
            vol.Optional("speakers", default=[]): cv.multi_select(speakers),
            vol.Optional("base_url", default=""): cv.string,
            vol.Optional("scan_minutes", default=DEFAULT_SCAN_MINUTES): vol.All(vol.Coerce(int), vol.Range(min=MIN_SCAN_MINUTES, max=MAX_SCAN_MINUTES)),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return MediaPlayerCloudOptionsFlow()


class MediaPlayerCloudOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        opts = dict(self.config_entry.data) | dict(self.config_entry.options)
        speakers = _speakers(self.hass)
        # Do not lose previously configured but currently unavailable speakers.
        for entity_id in opts.get("speakers", []):
            speakers.setdefault(entity_id, entity_id + " (offline)")
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Optional("speakers", default=opts.get("speakers", [])): cv.multi_select(speakers),
            vol.Optional("base_url", default=opts.get("base_url", "")): cv.string,
            vol.Optional("scan_minutes", default=opts.get("scan_minutes", DEFAULT_SCAN_MINUTES)): vol.All(vol.Coerce(int), vol.Range(min=MIN_SCAN_MINUTES, max=MAX_SCAN_MINUTES)),
        }))
