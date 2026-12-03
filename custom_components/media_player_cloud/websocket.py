"""WebSocket endpoints for frontend card, with admin-gated writes."""
from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import callback

from .const import DOMAIN
from .sources import SourceError

_LOGGER = logging.getLogger(__name__)


def manager_for(hass, msg):
    instances = hass.data.get(DOMAIN, {})
    instance = instances.get(msg.get("entry_id")) if msg.get("entry_id") else next(iter(instances.values()), None)
    if not instance:
        raise SourceError("NOT_CONFIGURED", "Tích hợp Media Player Cloud chưa được cài đặt.")
    return instance


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/status", vol.Optional("entry_id"): str})
@websocket_api.async_response
async def ws_status(hass, connection, msg):
    try:
        result = manager_for(hass, msg).status()
        if connection.user.is_admin:
            result["media_roots"] = manager_for(hass, msg).media_roots
        else:
            for source in result["sources"]:
                source.pop("url", None)
        connection.send_result(msg["id"], result)
    except SourceError as ex:
        connection.send_error(msg["id"], ex.code, str(ex))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe",
                                  vol.Optional("entry_id"): str})
@callback
def ws_subscribe(hass, connection, msg):
    """Push all session and catalog changes to every open dashboard immediately."""
    try:
        manager = manager_for(hass, msg)
    except SourceError as ex:
        connection.send_error(msg["id"], ex.code, str(ex))
        return

    @callback
    def forward():
        state = manager.status()
        if connection.user.is_admin:
            state["media_roots"] = manager.media_roots
        else:
            for source in state["sources"]:
                source.pop("url", None)
        connection.send_message(websocket_api.event_message(msg["id"], state))

    connection.subscriptions[msg["id"]] = manager.subscribe(forward)
    connection.send_result(msg["id"])
    forward()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/library",
                                  vol.Optional("entry_id"): str, vol.Optional("q", default=""): str,
                                  vol.Optional("source_id", default=""): str,
                                  vol.Optional("folder", default=""): str,
                                  vol.Optional("favorites", default=False): bool,
                                  vol.Optional("offset", default=0): vol.All(vol.Coerce(int), vol.Range(min=0)),
                                  vol.Optional("limit", default=100): vol.All(vol.Coerce(int), vol.Range(min=1, max=300)),
                                  vol.Optional("focus_track_id", default=""): str})
@websocket_api.async_response
async def ws_library(hass, connection, msg):
    try:
        manager = manager_for(hass, msg)
        connection.send_result(msg["id"], manager.library(q=msg["q"], source_id=msg["source_id"],
                          folder=msg["folder"], favorites=msg["favorites"], offset=msg["offset"],
                          limit=msg["limit"], focus_track_id=msg["focus_track_id"]))
    except SourceError as ex:
        connection.send_error(msg["id"], ex.code, str(ex))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/command",
                                  vol.Required("action"): str,
                                  vol.Optional("entry_id"): str,
                                  vol.Optional("data", default={}): dict})
@websocket_api.async_response
async def ws_command(hass, connection, msg):
    action = msg["action"]
    data = msg["data"]
    admin_actions = {"add_source", "edit_source", "delete_source", "rescan"}
    if action in admin_actions and not connection.user.is_admin:
        connection.send_error(msg["id"], "UNAUTHORIZED", "Chỉ quản trị viên được quản lý nguồn nhạc.")
        return
    try:
        manager = manager_for(hass, msg)
        result = {"ok": True}
        if action == "add_source":
            result = await manager.add_source(name=str(data.get("name", "")), kind=str(data.get("kind", "")),
                                              url=str(data.get("url", "")), api_key=str(data.get("api_key", "")),
                                              access_token=str(data.get("access_token", "")),
                                              scan_minutes=int(data.get("scan_minutes", 0)))
        elif action == "edit_source":
            update = {key: data[key] for key in ("name", "url", "api_key", "access_token", "scan_minutes") if key in data and data[key] != ""}
            result = await manager.edit_source(str(data.get("source_id", "")), **update)
        elif action == "delete_source":
            await manager.delete_source(str(data.get("source_id", "")))
        elif action == "rescan":
            source_id = str(data.get("source_id", ""))
            if source_id not in manager.sources:
                raise SourceError("SOURCE_NOT_FOUND", "Không có nguồn cần quét lại.")
            manager._spawn(manager.sync_source(source_id), "media_player_cloud_manual_scan")
        elif action == "cancel_pending_play":
            result = manager.cancel_pending_play()
        elif action == "audio_settings":
            result = manager.update_audio_settings(data)
        elif action == "favorite":
            manager.favorite(str(data.get("track_id", "")), bool(data.get("favorite", False)))
        elif action == "track_url":
            result = {"url": manager.signed_path(str(data.get("track_id", "")), "download" if data.get("download") is True else "stream", lifetime=600 if data.get("download") is True else 12 * 3600)}
        elif action == "play":
            queue = manager.ordered_queue(q=str(data.get("q", "")),
                source_id=str(data.get("source_id", "")), folder=str(data.get("folder", "")),
                favorites=bool(data.get("favorites", False)))
            outputs = data.get("outputs")
            if outputs is not None and not isinstance(outputs, list):
                raise SourceError("INVALID_OUTPUTS", "Danh sách loa không hợp lệ.")
            result = await manager.play(str(data.get("track_id", "")),
                str(data.get("output", "")), queue, outputs=outputs,
                grouped=bool(data.get("grouped", False)))
        elif action == "control":
            await manager.control(str(data.get("control", "")), data.get("value"),
                                  str(data.get("expected_track_id", "")), data.get("outputs"))
        else:
            raise SourceError("INVALID_ACTION", f"Thao tác không hỗ trợ: {action}")
        connection.send_result(msg["id"], result)
    except SourceError as ex:
        connection.send_error(msg["id"], ex.code, str(ex))
    except (ValueError, TypeError, KeyError) as ex:
        connection.send_error(msg["id"], "INVALID_INPUT", "Dữ liệu nhập không hợp lệ.")
    except Exception:
        _LOGGER.exception("Cloud WS operation failed: %s", action)
        connection.send_error(msg["id"], "UNEXPECTED", "Lỗi không mong đợi, xem log Home Assistant.")


def register(hass):
    websocket_api.async_register_command(hass, ws_status)
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_library)
    websocket_api.async_register_command(hass, ws_command)
