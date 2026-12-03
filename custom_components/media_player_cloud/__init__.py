"""Media Player Cloud integration: fast cache + asynchronous cloud scans."""
from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant

from .const import DOMAIN, PLATFORMS, URL_BASE, VERSION
from .http import CloudStreamView
from .manager import CloudManager
from .websocket import register as register_websocket

_LOGGER = logging.getLogger(__name__)


async def _register_card(hass: HomeAssistant):
    """Register AURA card module in storage-mode Lovelace without blocking startup."""
    lovelace = hass.data.get("lovelace")
    if not lovelace or getattr(lovelace, "resource_mode", None) != "storage":
        _LOGGER.info("Lovelace YAML mode: add resource %s/aura-player-card.js?v=%s manually", URL_BASE, VERSION)
        return
    resources = lovelace.resources
    # Explicitly load existing resources first: otherwise a custom integration can
    # overwrite the stored Lovelace registry when the UI has not requested it yet.
    if not resources.loaded:
        try:
            await resources.async_load()
            resources.loaded = True
        except Exception:
            _LOGGER.exception("Cannot load existing Lovelace resources; refusing to modify them")
            return
    url = f"{URL_BASE}/aura-player-card.js?v={VERSION}"
    existing = next((r for r in resources.async_items() if r.get("url", "").split("?")[0] == url.split("?")[0]), None)
    try:
        if existing:
            if existing["url"] != url:
                await resources.async_update_item(existing["id"], {"res_type": "module", "url": url})
                _LOGGER.info("Updated AURA card resource to %s", VERSION)
        else:
            await resources.async_create_item({"res_type": "module", "url": url})
            _LOGGER.info("Automatically registered AURA Lovelace card")
    except Exception:
        _LOGGER.exception("Unable to register Lovelace resource automatically")


async def async_setup(hass: HomeAssistant, config: dict):
    hass.data.setdefault(DOMAIN, {})
    register_websocket(hass)
    hass.http.register_view(CloudStreamView())
    await hass.http.async_register_static_paths([
        StaticPathConfig(URL_BASE, str(Path(__file__).parent / "frontend"), False)
    ])

    async def after_start(_event=None):
        hass.async_create_background_task(_register_card(hass), "media_player_cloud_register_card")

    if hass.state == CoreState.running:
        await after_start()
    else:
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, after_start)
    return True


async def async_setup_entry(hass: HomeAssistant, entry):
    manager = CloudManager(hass, entry)
    hass.data[DOMAIN][entry.entry_id] = manager
    try:
        await manager.async_start()
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        await manager.async_stop()
        raise
    entry.async_on_unload(entry.add_update_listener(_options_updated))
    return True


async def _options_updated(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        manager = hass.data[DOMAIN].pop(entry.entry_id, None)
        if manager:
            await manager.async_stop()
    return unloaded
