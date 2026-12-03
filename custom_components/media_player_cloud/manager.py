"""Cached cloud catalogue and playback controller."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import hashlib
import hmac
import logging
import math
import secrets
import time
from urllib.parse import urlparse, urlencode
from uuid import uuid4

from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.helpers.storage import Store
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval, async_track_state_change_event
from homeassistant.helpers.network import get_url
from homeassistant.core import callback

from .const import (DEFAULT_SCAN_MINUTES, DOMAIN, HTTP_BASE, MIN_SCAN_MINUTES,
                    MAX_SCAN_MINUTES, SYNC_TICK)
from .sources import SourceError, scan, validate_source
from .artwork import ArtworkResolver
from .local_sources import (LOCAL_KINDS, configured_media_roots, scan_local_source,
                            validate_local_source)

_LOGGER = logging.getLogger(__name__)

# One canonical preset table for the Home Assistant state and all AURA cards.
# Keep the values in sync with AURA_PRESETS in frontend/aura-player-card.js.
AUDIO_PRESETS = {
    "flat": [0, 0, 0, 0, 0], "bass": [7, 4, 0, -1, 1],
    "vocal": [-2, 1, 5, 4, 1], "warm": [3, 2, -1, -4, -6],
    "cinema": [6, 3, -2, 3, 5], "rock": [4, 1, -2, 2, 4],
    "jazz": [2, 1, 0, 2, 3],
}


def default_audio_settings():
    """Use independent values; no mutable default data escapes across entries."""
    return {"preset": "flat", "gains": [0, 0, 0, 0, 0],
            "preamp": 0.0, "balance": 0.0, "compression": False, "speed": 1.0}


def validate_audio_settings(value):
    """Validate remote input and stored state before applying it in a browser."""
    if not isinstance(value, dict):
        raise SourceError("INVALID_AUDIO_SETTINGS", "Cấu hình âm thanh không hợp lệ.")
    settings = default_audio_settings()
    preset = value.get("preset", settings["preset"])
    if preset not in (*AUDIO_PRESETS, "custom"):
        raise SourceError("INVALID_EQ_PRESET", "EQ preset không hợp lệ.")
    gains = value.get("gains", settings["gains"])
    if not isinstance(gains, (list, tuple)) or len(gains) != 5 or any(
            isinstance(x, bool) or not isinstance(x, (int, float))
            or not math.isfinite(x) or not -12 <= x <= 12 for x in gains):
        raise SourceError("INVALID_EQ_GAINS", "EQ phải có 5 mức từ -12 đến +12 dB.")
    # A named preset always means its canonical EQ curve; edited curves are custom.
    if preset != "custom" and list(gains) != AUDIO_PRESETS[preset]:
        preset = "custom"
    settings["preset"] = preset
    settings["gains"] = [float(x) for x in gains]
    for name, low, high in (("preamp", -12, 6), ("balance", -100, 100), ("speed", .5, 2)):
        v = value.get(name, settings[name])
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not low <= v <= high:
            raise SourceError("INVALID_AUDIO_SETTINGS", f"{name} phải nằm trong khoảng {low} đến {high}.")
        settings[name] = float(v)
    if type(value.get("compression", False)) is not bool:
        raise SourceError("INVALID_AUDIO_SETTINGS", "Compressor phải là bật hoặc tắt.")
    settings["compression"] = value.get("compression", False)
    return settings



class CloudManager:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        # Tiny sound-profile file: tweaking EQ never rewrites the entire music catalogue.
        self.audio_store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.audio")
        self.sources: dict[str, dict] = {}
        self.tracks: dict[str, dict] = {}
        self.selected_output = ""  # Backwards-compatible primary speaker.
        self.selected_outputs: list[str] = []
        self.grouped = False
        self.browser_volume = 0.85
        self.browser_muted = False
        self.audio_settings = default_audio_settings()
        self.playback_mode = "browser"
        self.position = 0.0
        self.position_updated_at = time.time()
        self.shuffle = False
        self.repeat = "off"
        self.revision = 0
        self.catalog_revision = 0
        self.last_playback_error = ""
        self._play_lock = asyncio.Lock()
        # A single short-lived speaker reservation; never restored on HA restart.
        # Waiting is event driven and does not block Home Assistant startup.
        self._pending_play = None
        self._pending_worker_task = None
        self._pending_wakeup = asyncio.Event()
        self._owned_outputs = {}  # entity_id -> track_id last launched by AURA
        self._queue_lock = asyncio.Lock()
        self._unsub_speaker_states = None
        self._unsub_stop_services = None
        self._external_stop_generation = -1
        self._external_stop_until = 0.0
        self._speaker_notification_handle = None
        self.current_track_id = ""
        self.last_played_track_id = ""
        self.queue = []
        self._transport_generation = 0
        self._speaker_end_task = None
        self._ended_guard_track = ""
        self._ended_guard_until = 0.0
        self.playing = False
        self.stopped = True
        self.secret = secrets.token_hex(32)
        self._lock = asyncio.Lock()
        self._busy_sources: set[str] = set()
        self._listeners = []
        self._tasks: set[asyncio.Task] = set()
        self._unsub_tick = None
        self._stopping = False
        self.session = async_get_clientsession(hass)
        self.artwork = ArtworkResolver(self)

    @property
    def media_roots(self):
        """Directories Home Assistant explicitly exposes as media libraries."""
        return configured_media_roots(self.hass)

    async def _validate_source(self, kind, url, api_key="", access_token=""):
        if kind in LOCAL_KINDS:
            return await self.hass.async_add_executor_job(
                validate_local_source, url, self.media_roots)
        return validate_source(kind, url, api_key, access_token)

    @property
    def settings(self):
        return dict(self.entry.data) | dict(self.entry.options)

    async def async_start(self):
        # Local JSON reads run concurrently; no cloud/NAS API call during startup.
        saved, saved_audio = await asyncio.gather(self.store.async_load(), self._load_audio_preferences())
        saved = saved or {}
        saved_audio = saved_audio or {}
        await self.artwork.async_start()

        self.sources = {x["id"]: x for x in saved.get("sources", []) if isinstance(x, dict) and "id" in x}
        self.tracks = {x["id"]: x for x in saved.get("tracks", []) if isinstance(x, dict) and "id" in x}
        self.secret = saved.get("secret") or self.secret
        self.selected_output = saved.get("selected_output", "")
        stored_outputs = saved.get("selected_outputs")
        if not isinstance(stored_outputs, list):
            stored_outputs = [self.selected_output] if self.selected_output else []
        allowed = set(self.settings.get("speakers", []))
        self.selected_outputs = list(dict.fromkeys(x for x in stored_outputs if isinstance(x, str) and x in allowed))
        self.selected_output = self.selected_outputs[0] if self.selected_outputs else ""
        self.playback_mode = "speakers" if self.selected_outputs else "browser"
        self.grouped = bool(saved.get("grouped", False) and len(self.selected_outputs) > 1)
        self.browser_volume = min(1.0, max(0.0, float(saved.get("browser_volume", 0.85))))
        self.browser_muted = bool(saved.get("browser_muted", False))
        try:
            self.audio_settings = validate_audio_settings(
                saved_audio.get("audio_settings", saved.get("audio_settings", default_audio_settings())))
        except SourceError as err:
            _LOGGER.warning("Invalid saved AURA sound settings; using defaults: %s", err.code)
            self.audio_settings = default_audio_settings()
        self.current_track_id = saved.get("current_track_id", "")
        self.last_played_track_id = saved.get("last_played_track_id", self.current_track_id)
        queue = saved.get("queue", [])
        self.queue = [x for x in queue if isinstance(x, str) and x in self.tracks] if isinstance(queue, list) else []
        if not self.queue and self.current_track_id in self.tracks:
            self.queue = self.ordered_queue()
        self.position = max(0.0, float(saved.get("position", 0) or 0))
        self.shuffle = bool(saved.get("shuffle", False))
        self.repeat = saved.get("repeat", "off") if saved.get("repeat") in ("off", "one", "all") else "off"
        # No playback is restarted implicitly after HA restart.
        self.playing = False
        self.stopped = True
        self._unsub_speaker_states = async_track_state_change_event(
            self.hass, self.settings.get("speakers", []), self._speaker_state_changed)
        # Event-only: no cloud calls, polling, or startup delay. Catch Stop issued
        # by HA more-info dialogs, automations and other integrations.
        self._unsub_stop_services = self.hass.bus.async_listen(
            EVENT_CALL_SERVICE, self._speaker_service_called)

        self._unsub_tick = async_track_time_interval(self.hass, self._on_tick, SYNC_TICK)
        # Cached library is usable immediately; no cloud API calls block HA startup.
        self._spawn(self._initial_sync(), "media_player_cloud_initial_sync")
        _LOGGER.info("Media Player Cloud ready from cache: %d sources, %d tracks", len(self.sources), len(self.tracks))

    async def _load_audio_preferences(self):
        try:
            return await self.audio_store.async_load() or {}
        except Exception:
            # Damaged optional settings must never prevent Home Assistant startup.
            _LOGGER.exception("Unable to read AURA sound preferences; using cached defaults")
            return {}

    async def _initial_sync(self):
        await asyncio.sleep(25)
        if self._stopping:
            return
        await self.async_check_due(force=True)

    @callback
    def _on_tick(self, _now):
        self._spawn(self.async_check_due(), "media_player_cloud_periodic_sync")

    def _spawn(self, coro, name: str):
        if self._stopping:
            coro.close()
            return
        task = self.hass.async_create_background_task(coro, name)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    async def async_stop(self):
        self._stopping = True
        self._cancel_pending_play(notify=False)
        if self._unsub_tick:
            self._unsub_tick()
        if self._unsub_speaker_states:
            self._unsub_speaker_states()
        if self._unsub_stop_services:
            self._unsub_stop_services()
        if self._speaker_notification_handle:
            self._speaker_notification_handle.cancel()
            self._speaker_notification_handle = None
        if self._speaker_end_task and not self._speaker_end_task.done():
            self._speaker_end_task.cancel()
        for task in list(self._tasks):
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        await asyncio.gather(self.store.async_save(self._snapshot()),
                             self.audio_store.async_save(self._audio_snapshot()))

    def _audio_snapshot(self):
        return {"audio_settings": dict(self.audio_settings, gains=list(self.audio_settings["gains"]))}

    def _snapshot(self):
        return {"sources": list(self.sources.values()), "tracks": list(self.tracks.values()),
                "secret": self.secret, "selected_output": self.selected_output,
                "current_track_id": self.current_track_id,
                "last_played_track_id": self.last_played_track_id,
                "queue": self.queue if len(self.queue) <= 500 else [],
                "selected_outputs": self.selected_outputs, "grouped": self.grouped,
                "position": self.position, "shuffle": self.shuffle, "repeat": self.repeat,
                "browser_volume": self.browser_volume, "browser_muted": self.browser_muted,
                "audio_settings": dict(self.audio_settings, gains=list(self.audio_settings["gains"]))}

    def save(self):
        self.store.async_delay_save(self._snapshot, 3)

    def subscribe(self, cb):
        self._listeners.append(cb)
        return lambda: self._listeners.remove(cb) if cb in self._listeners else None

    def notify(self, *, catalog=False):
        self.revision += 1
        if catalog:
            self.catalog_revision += 1
        for cb in list(self._listeners):
            try:
                cb()
            except Exception:
                _LOGGER.exception("Error in Media Player Cloud update listener")

    @callback
    def _speaker_service_called(self, event):
        """Remember an explicit HA Stop sent to any of our selected outputs.

        The subsequent state_changed event alone cannot distinguish Stop from
        normal end-of-track; both normally report idle. Listen to one cheap HA
        event instead of polling. For commands sent outside HA (remote buttons),
        the near-end position check below is the conservative fallback.
        """
        if (self._stopping or self.stopped or self.playback_mode != "speakers"
                or event.data.get("domain") != "media_player"
                or event.data.get("service") != "media_stop"):
            return
        data = event.data.get("service_data") or {}
        target = event.data.get("target") or data.get("target") or {}
        raw = data.get("entity_id") or target.get("entity_id")
        entities = {raw} if isinstance(raw, str) else set(raw or []) if isinstance(raw, (list, tuple, set)) else set()
        if not entities.intersection(self.selected_outputs):
            return
        self._external_stop_generation = self._transport_generation
        self._external_stop_until = time.monotonic() + 8.0
        _LOGGER.debug("AURA external media_stop command observed for %s", sorted(entities.intersection(self.selected_outputs)))
        # Some devices already reported idle before the call_service event is
        # delivered; reconcile in that case too.
        if not self._play_lock.locked() and not self._any_active_speakers():
            self._mark_speaker_stopped("explicit HA media_stop")

    def _any_active_speakers(self):
        """Pause and buffering are live sessions, not the same as Stop."""
        return any(
            (state := self.hass.states.get(entity_id)) is not None
            and state.state in ("playing", "paused", "buffering")
            for entity_id in self.selected_outputs
        )

    def _external_stop_pending(self):
        return (self._external_stop_generation == self._transport_generation
                and time.monotonic() < self._external_stop_until)

    @staticmethod
    def _speaker_at_track_end(old_state, new_state):
        """Return True only when a speaker reported a known, near-complete track.

        An idle/off transition with no trustworthy duration/position is *not*
        evidence that playback completed; treating it as such was the source
        of unexpected auto-replays after pressing Stop in Home Assistant.
        """
        old_attrs = old_state.attributes if old_state is not None else {}
        new_attrs = new_state.attributes if new_state is not None else {}
        duration = new_attrs.get("media_duration") or old_attrs.get("media_duration")
        if (isinstance(duration, bool) or not isinstance(duration, (int, float))
                or not math.isfinite(duration) or duration <= 0):
            return False
        positions = []
        for attrs in (old_attrs, new_attrs):
            pos = attrs.get("media_position")
            if (isinstance(pos, bool) or not isinstance(pos, (int, float))
                    or not math.isfinite(pos) or pos < 0):
                continue
            positions.append(float(pos))
        if not positions:
            return False
        # Real devices may be a few seconds short due to buffering and delayed
        # state updates. Never infer completion just from the idle state.
        tolerance = min(5.0, max(2.0, duration * 0.015))
        return max(positions) >= duration - tolerance

    def _mark_speaker_stopped(self, reason):
        if self.stopped:
            return
        _LOGGER.info("AURA speaker playback stopped externally (%s); track=%s", reason, self.current_track_id)
        # A new transport generation invalidates any pending end-of-track task.
        self._set_state(playing=False, position=0, stopped=True)
        if self._speaker_end_task and not self._speaker_end_task.done():
            self._speaker_end_task.cancel()

    @callback
    def _speaker_state_changed(self, event):
        """Synchronize external speaker controls without interpreting Stop as EOF."""
        entity_id = event.data.get("entity_id")
        # All configured outputs can be queued even before AURA selects them.
        if self._pending_play and entity_id in self._pending_play["outputs"]:
            self._pending_wakeup.set()
        if entity_id not in self.selected_outputs or not self.current_track_id:
            return
        new_state = event.data.get("new_state")
        if new_state is None:
            return
        previous = event.data.get("old_state")
        media_id = str(new_state.attributes.get("media_content_id") or "")
        if new_state.state in ("idle", "off", "unavailable", "unknown") or (
            media_id and not self._media_id_is_ours(media_id)
        ):
            self._owned_outputs.pop(entity_id, None)
        states = [self.hass.states.get(x) for x in self.selected_outputs]
        playing = any(s is not None and s.state == "playing" for s in states)
        known = any(s is not None and s.state in ("playing", "paused", "buffering", "idle", "off") for s in states)

        # Ignore transient media-player state updates while AURA is replacing a
        # track; _set_state() will publish the new session after play_media.
        if (self.playback_mode == "speakers" and not self._play_lock.locked()
                and not self.stopped and not self._any_active_speakers()
                and new_state.state in ("idle", "off")):
            natural_end = (previous is not None and previous.state in ("playing", "buffering")
                           and not self._external_stop_pending()
                           and self._speaker_at_track_end(previous, new_state))
            if natural_end:
                if self._speaker_end_task is None or self._speaker_end_task.done():
                    self._speaker_end_task = self._spawn(
                        self._confirm_speaker_end(entity_id, self.current_track_id,
                                                  self._transport_generation),
                        "media_player_cloud_speaker_end")
            else:
                self._mark_speaker_stopped("speaker became idle/off before end of track")

        if known and self.playing != playing:
            if not playing and not self.stopped:
                self.position = self._current_position()
            self.playing = playing
            self.position_updated_at = time.time()
        if self._speaker_notification_handle is None and not self._stopping:
            self._speaker_notification_handle = self.hass.loop.call_later(
                0.25, self._flush_speaker_notification)

    async def _confirm_speaker_end(self, entity_id, track_id, generation):
        """Advance *only* a confirmed natural finish, never a remote Stop."""
        try:
            await asyncio.sleep(1.1)
            if (self._stopping or self.stopped or self._transport_generation != generation
                    or self.current_track_id != track_id or self.playback_mode != "speakers"
                    or entity_id not in self.selected_outputs or self._external_stop_pending()
                    or self._any_active_speakers()):
                return
            state = self.hass.states.get(entity_id)
            if state is None or state.state not in ("idle", "off"):
                return
            # Set the transient playing flag only for a confirmed natural end.
            self.playing = True
            await self.control("ended", expected_track_id=track_id)
        except asyncio.CancelledError:
            raise
        except Exception:
            _LOGGER.exception("Unable to advance naturally completed track %s", track_id)
            self._set_state(playing=False, position=0, stopped=True)

    @callback
    def _flush_speaker_notification(self):
        self._speaker_notification_handle = None
        if not self._stopping:
            self.notify()

    def _current_position(self):
        # An external Stop can leave old media_position attributes on a Cast/DLNA
        # entity. Do not resurrect a stale progress bar after resetting to zero.
        if self.stopped:
            return max(0.0, self.position)
        if self.playback_mode == "speakers" and self.selected_output:
            state = self.hass.states.get(self.selected_output)
            if state:
                attributes = state.attributes
                position = attributes.get("media_position")
                if isinstance(position, (int, float)):
                    updated = attributes.get("media_position_updated_at")
                    if state.state == "playing" and updated:
                        try:
                            moment = datetime.fromisoformat(updated.replace("Z", "+00:00")) if isinstance(updated, str) else updated
                            position += max(0.0, (datetime.now(timezone.utc) - moment).total_seconds())
                        except (ValueError, TypeError, AttributeError):
                            pass
                    return max(0.0, float(position))
        return max(0.0, self.position + (time.time() - self.position_updated_at if self.playing else 0.0))


    @property
    def outputs(self):
        configured = self.settings.get("speakers", [])
        result = []
        for entity_id in configured:
            state = self.hass.states.get(entity_id)
            attrs = state.attributes if state else {}
            result.append({"entity_id": entity_id,
                           "name": state.name if state else entity_id,
                           "state": state.state if state else "unavailable",
                           "volume_level": attrs.get("volume_level"),
                           "is_volume_muted": attrs.get("is_volume_muted"),
                           "supported_features": attrs.get("supported_features", 0)})
        return result

    def _public_source(self, x):
        return {k: v for k, v in x.items() if k not in ("api_key", "access_token", "share_id", "resource_key", "local_path")}

    def public_sources(self):
        return [self._public_source(s) | {"syncing": s["id"] in self._busy_sources,
                  "track_count": sum(t["source_id"] == s["id"] for t in self.tracks.values())}
                for s in self.sources.values()]

    async def add_source(self, *, name, kind, url, api_key="", access_token="", scan_minutes=0):
        meta = await self._validate_source(kind, url, api_key, access_token)
        interval = int(scan_minutes or self.settings.get("scan_minutes", DEFAULT_SCAN_MINUTES))
        if interval < MIN_SCAN_MINUTES or interval > MAX_SCAN_MINUTES:
            raise SourceError("INVALID_INTERVAL", "Chu kỳ phải từ 5 đến 1440 phút.")
        source = {"id": uuid4().hex, "name": name.strip()[:100] or kind, "kind": kind,
                  "url": url.strip(), "api_key": api_key.strip(), "access_token": access_token.strip(),
                  "scan_minutes": interval, "status": "pending", "error_code": "", "error": "",
                  "last_scan": 0, "last_success": 0, "changes": 0} | meta
        async with self._lock:
            self.sources[source["id"]] = source
            self.save()
        self.notify(catalog=True)
        self._spawn(self.sync_source(source["id"]), f"media_player_cloud_scan_{source['id']}")
        return self._public_source(source)

    async def edit_source(self, source_id, **changes):
        async with self._lock:
            old = self.sources.get(source_id)
            if not old:
                raise SourceError("SOURCE_NOT_FOUND", "Nguồn đã bị xóa.")
            new = dict(old)
            for field in ("name", "url", "api_key", "access_token", "scan_minutes"):
                if field in changes and changes[field] is not None:
                    new[field] = changes[field]
            interval = int(new.get("scan_minutes") or DEFAULT_SCAN_MINUTES)
            if not MIN_SCAN_MINUTES <= interval <= MAX_SCAN_MINUTES:
                raise SourceError("INVALID_INTERVAL", "Chu kỳ phải từ 5 đến 1440 phút.")
            new["scan_minutes"] = interval
            new.update(await self._validate_source(new["kind"], new["url"], new.get("api_key", ""), new.get("access_token", "")))
            self.sources[source_id] = new
            self.save()
        self.notify(catalog=True)
        self._spawn(self.sync_source(source_id), f"media_player_cloud_rescan_{source_id}")
        return self._public_source(new)

    async def delete_source(self, source_id):
        async with self._lock:
            if source_id not in self.sources:
                raise SourceError("SOURCE_NOT_FOUND", "Nguồn không tồn tại.")
            self.sources.pop(source_id)
            for track_id in [k for k, v in self.tracks.items() if v.get("source_id") == source_id]:
                self.tracks.pop(track_id, None)
            if self.current_track_id not in self.tracks:
                self.current_track_id = ""
                self.playing = False
            self.save()
        self.notify(catalog=True)

    async def async_check_due(self, force=False):
        now = time.time()
        due = [s["id"] for s in self.sources.values() if force or now - s.get("last_scan", 0) >= s["scan_minutes"] * 60]
        # Limit provider calls; no parallel stampede at startup.
        for sid in due:
            if self._stopping:
                break
            await self.sync_source(sid)

    async def sync_source(self, source_id):
        if source_id in self._busy_sources:
            return
        source = self.sources.get(source_id)
        if source is None or self._stopping:
            return
        self._busy_sources.add(source_id)
        source["status"] = "syncing"
        self.notify()
        try:
            if source["kind"] in LOCAL_KINDS:
                # os.scandir/stat can block on slow or disconnected NAS mounts.
                # Never run filesystem work on Home Assistant's event loop.
                result = await self.hass.async_add_executor_job(
                    scan_local_source, dict(source), self.media_roots)
            else:
                result = await scan(self.session, dict(source))
            async with self._lock:
                if source_id not in self.sources:
                    return
                before = {k: v for k, v in self.tracks.items() if v.get("source_id") == source_id}
                new = {}
                changes = 0
                for track in result:
                    previous = before.get(track["id"])
                    if previous:
                        track["favorite"] = bool(previous.get("favorite"))
                    compare_fields = ("name", "folder", "modified", "size", "cover_id", "cover_mime", "cover_modified", "mime")
                    if previous is None or any(previous.get(key) != track.get(key) for key in compare_fields):
                        changes += 1
                    new[track["id"]] = track
                changes += len(before.keys() - new.keys())
                for key in before:
                    self.tracks.pop(key, None)
                self.tracks.update(new)
                now = time.time()
                current = self.sources[source_id]
                current.update(status="ok", error_code="", error="", last_scan=now,
                               last_success=now, changes=changes)
                self.save()
                _LOGGER.info("Source %s synchronized: %d tracks, %d changes", source_id[:8], len(result), changes)
        except SourceError as ex:
            current = self.sources.get(source_id)
            if current:
                current.update(status="error", error_code=ex.code, error=str(ex), last_scan=time.time())
                self.save()
            _LOGGER.warning("Source %s sync failed [%s]: %s", source_id[:8], ex.code, ex)
        except Exception:
            _LOGGER.exception("Unexpected source %s sync failure", source_id[:8])
            current = self.sources.get(source_id)
            if current:
                current.update(status="error", error_code="UNKNOWN", error="Lỗi không mong đợi; kiểm tra nhật ký Home Assistant.", last_scan=time.time())
                self.save()
        finally:
            self._busy_sources.discard(source_id)
            self.notify(catalog=True)

    def folders(self, source_id=None):
        found = set()
        for t in self.tracks.values():
            if source_id and t["source_id"] != source_id:
                continue
            path = t.get("folder", "")
            while path:
                found.add((t["source_id"], path))
                path = path.rpartition("/")[0]
        return [{"source_id": s, "path": path, "name": path.rsplit("/", 1)[-1]} for s, path in sorted(found)]

    def library(self, *, q="", source_id="", folder="", favorites=False, offset=0, limit=100, focus_track_id=""):
        """Return the page containing the active track when requested."""
        search = q.strip().casefold()
        matches = []
        for t in self.tracks.values():
            if source_id and t["source_id"] != source_id:
                continue
            if folder and not (t.get("folder") == folder or t.get("folder", "").startswith(folder + "/")):
                continue
            if favorites and not t.get("favorite"):
                continue
            if search and search not in (t["title"] + " " + t["artist"] + " " + t["name"]).casefold():
                continue
            matches.append(t)
        matches.sort(key=lambda t: (t["source_id"], t.get("folder", "").casefold(), t["title"].casefold()))
        if focus_track_id and offset == 0:
            for idx, track in enumerate(matches):
                if track["id"] == focus_track_id:
                    offset = idx // limit * limit
                    break
        return {"total": len(matches), "offset": offset,
                "items": [self.public_track(t) for t in matches[offset:offset + limit]]}

    def ordered_queue(self, *, q="", source_id="", folder="", favorites=False):
        """Build a complete server-side queue, not just the visible UI page."""
        search = q.strip().casefold()
        selected = [t for t in self.tracks.values()
                    if (not source_id or t["source_id"] == source_id)
                    and (not folder or t.get("folder") == folder or t.get("folder", "").startswith(folder + "/"))
                    and (not favorites or t.get("favorite"))
                    and (not search or search in (t["title"] + " " + t["artist"] + " " + t["name"]).casefold())]
        selected.sort(key=lambda t: (t["source_id"], t.get("folder", "").casefold(), t["title"].casefold()))
        return [t["id"] for t in selected]

    @staticmethod
    def default_cover_url(track):
        """Instant local cover for HA media entities; independent of cloud APIs."""
        names = ("vinyl-gold", "piano-teal", "sunset-lofi", "cosmic-headphones",
                 "aurora-wave", "midnight-melody")
        key = str(track.get("id") or track.get("title") or "aura")
        digest = 0
        for c in key:
            digest = (digest * 31 + ord(c)) & 0xffffffff
        return f"/media_player_cloud_static/covers/{names[digest % len(names)]}.webp"

    def public_track(self, track):
        public = {k: v for k, v in track.items() if k not in ("file_id", "drive_id", "resource_key", "cover_id", "cover_drive_id", "cover_resource_key")}
        if self.artwork.image_file(track):
            public["cover_url"] = self.signed_path(track["id"], "artwork", lifetime=12 * 3600)
            public["cover_source"] = self.artwork.index[track["id"]].get("provider", "cache")
        elif track.get("cover_id"):
            public["cover_url"] = self.signed_path(track["id"], "cover", lifetime=12 * 3600)
            if track.get("cover_modified"):
                public["cover_url"] += "&rev=" + hashlib.sha256(str(track["cover_modified"]).encode()).hexdigest()[:12]
            public["cover_source"] = "source"
        return public

    def signed_path(self, track_id, kind="stream", lifetime=12 * 3600):
        if track_id not in self.tracks:
            raise SourceError("TRACK_NOT_FOUND", "Bài nhạc không còn trong thư viện.")
        # Keep artwork URLs stable across frequent WebSocket status updates.
        exp = (int(time.time() // 600) + max(1, lifetime // 600)) * 600 if kind in ("cover", "artwork") else int(time.time()) + lifetime
        msg = f"{self.entry.entry_id}:{track_id}:{kind}:{exp}"
        token = hmac.new(self.secret.encode(), msg.encode(), hashlib.sha256).hexdigest()
        return f"{HTTP_BASE}/{kind}/{self.entry.entry_id}/{track_id}?{urlencode({'exp': exp, 'sig': token})}"

    def validate_signature(self, track_id, kind, exp, sig):
        try:
            timestamp = int(exp)
            if timestamp < time.time() or timestamp > time.time() + 86400:
                return False
            expected = hmac.new(self.secret.encode(),
                                f"{self.entry.entry_id}:{track_id}:{kind}:{timestamp}".encode(),
                                hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, sig) and track_id in self.tracks
        except (TypeError, ValueError):
            return False

    def accessible_base_url(self):
        option = self.settings.get("base_url", "").rstrip("/")
        if option:
            parsed = urlparse(option)
            if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.username:
                raise SourceError("INVALID_BASE_URL", "URL Home Assistant cấu hình không hợp lệ.")
            return option
        try:
            return get_url(self.hass, prefer_external=False).rstrip("/")
        except Exception as ex:
            raise SourceError("MISSING_BASE_URL", "Cần cấu hình Home Assistant URL mà loa có thể truy cập.") from ex

    def _validate_outputs(self, outputs):
        if outputs is None:
            outputs = self.selected_outputs
        if not isinstance(outputs, list) or any(not isinstance(x, str) for x in outputs):
            raise SourceError("INVALID_OUTPUTS", "Danh sách loa phải là một mảng entity_id hợp lệ.")
        unique = list(dict.fromkeys(outputs))
        allowed = set(self.settings.get("speakers", []))
        if any(x not in allowed for x in unique):
            raise SourceError("SPEAKER_NOT_CONFIGURED", "Có loa chưa được cho phép trong cấu hình tích hợp.")
        return unique

    def _set_state(self, *, track_id=None, outputs=None, grouped=None, playing=None, position=None, stopped=None):
        if self.playing:
            self.position = self._current_position()
        if track_id is not None:
            self.current_track_id = track_id
            if track_id:
                self.last_played_track_id = track_id
            self._transport_generation += 1
        if stopped is True:
            self._transport_generation += 1
        if outputs is not None:
            self.selected_outputs = list(outputs)
            self.selected_output = outputs[0] if outputs else ""
            self.playback_mode = "speakers" if outputs else "browser"
        if grouped is not None:
            self.grouped = bool(grouped)
        if position is not None:
            self.position = max(0.0, float(position))
        if playing is not None:
            self.playing = playing
        if stopped is not None:
            self.stopped = stopped
        self.position_updated_at = time.time()
        self.save()
        self.notify()
        # Image lookup happens in the background and must not delay playback.
        if track_id is not None and track_id in self.tracks:
            self.artwork.schedule(self.tracks[track_id])

    async def _call_outputs(self, service, outputs, data=None):
        """Dispatch to speakers concurrently; report partial failures by entity ID."""
        if not outputs:
            return [], []
        async def call(entity_id):
            try:
                await self.hass.services.async_call(
                    "media_player", service, {"entity_id": entity_id, **(data or {})}, blocking=True)
                return None
            except Exception as ex:
                _LOGGER.warning("Speaker %s %s failed: %s", entity_id, service, type(ex).__name__)
                return f"{entity_id}: {type(ex).__name__}"
        results = await asyncio.gather(*(call(x) for x in outputs))
        failures = [x for x in results if x]
        successes = [x for x, result in zip(outputs, results) if not result]
        return successes, failures

    def _media_id_is_ours(self, media_id: str) -> bool:
        """Recognize our signed stream without storing an expiring URL."""
        return f"{HTTP_BASE}/stream/{self.entry.entry_id}/" in media_id

    def _speaker_busy_reason(self, entity_id):
        """Busy means another media session owns the speaker, not simply 'on'.

        HA doesn't expose an ownership flag. Prefer media_content_id, and only
        fall back to the AURA ownership marker when a device omits that field.
        """
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            return "Không kết nối / chưa có trạng thái"
        if state.state not in ("playing", "paused", "buffering"):
            return ""
        media_id = str(state.attributes.get("media_content_id") or "")
        if media_id:
            return "" if self._media_id_is_ours(media_id) else "Loa đang phát nguồn khác"
        if (not self.stopped and self.playback_mode == "speakers"
                and entity_id in self.selected_outputs
                and self._owned_outputs.get(entity_id) == self.current_track_id):
            return ""
        return "Loa đang được sử dụng (không có media_content_id)"

    def _cancel_pending_play(self, *, notify=True):
        pending = self._pending_play
        self._pending_play = None
        if self._pending_worker_task and not self._pending_worker_task.done():
            if self._pending_worker_task is not asyncio.current_task():
                self._pending_worker_task.cancel()
        self._pending_wakeup.set()
        if pending and notify:
            self.notify()
        return bool(pending)

    def cancel_pending_play(self):
        """Cancel a queued request only; don't stop a speaker already playing."""
        return {"cancelled": self._cancel_pending_play()}

    async def _play_now(self, track_id, targets, queue, grouped):
        """Run under _play_lock; only outputs confirmed free or owned by AURA."""
        track = self.tracks[track_id]
        old_outputs = list(self.selected_outputs) if self.playback_mode == "speakers" else []
        old_grouped = self.grouped
        if targets:
            url = self.accessible_base_url() + self.signed_path(track_id)
            mime = track.get("mime") or "audio/mpeg"
            if old_grouped and (not grouped or old_outputs != targets):
                if old_outputs and not self._speaker_busy_reason(old_outputs[0]):
                    await self._call_outputs("media_stop", old_outputs[:1])
                _ok, unjoin_errors = await self._call_outputs("unjoin", old_outputs[1:])
                if unjoin_errors:
                    raise SourceError("GROUP_UNJOIN_FAILED", "Không tách được nhóm loa cũ: " + "; ".join(unjoin_errors))
                old_outputs = []
            if grouped:
                leader = targets[0]
                try:
                    await self.hass.services.async_call(
                        "media_player", "join", {"entity_id": leader, "group_members": targets[1:]},
                        blocking=True)
                except Exception as ex:
                    raise SourceError("GROUPING_FAILED", f"Không ghép được nhóm multiroom từ {leader}: {type(ex).__name__}.") from ex
                successful, failed = await self._call_outputs("play_media", [leader],
                    {"media_content_id": url, "media_content_type": mime})
                if successful:
                    successful = list(targets)
            else:
                successful, failed = await self._call_outputs("play_media", targets,
                    {"media_content_id": url, "media_content_type": mime})
            if not successful:
                raise SourceError("SPEAKER_PLAY_FAILED", "Không loa nào phát được. " + "; ".join(failed))
            removed = [x for x in old_outputs if x not in successful
                       and self._owned_outputs.get(x) == self.current_track_id
                       and not self._speaker_busy_reason(x)]
            if removed:
                await self._call_outputs("media_stop", removed)
            for x in successful:
                self._owned_outputs[x] = track_id
            for x in removed:
                self._owned_outputs.pop(x, None)
            self.last_playback_error = "; ".join(failed)
            self.queue = [x for x in (queue or []) if x in self.tracks] or self.ordered_queue()
            self._set_state(track_id=track_id, outputs=successful, grouped=grouped,
                            playing=True, position=0, stopped=False)
            return {"outputs": successful, "failures": failed, "grouped": grouped}
        if old_outputs:
            owned = [x for x in (old_outputs[:1] if old_grouped else old_outputs)
                     if self._owned_outputs.get(x) == self.current_track_id
                     and not self._speaker_busy_reason(x)]
            if owned:
                await self._call_outputs("media_stop", owned)
            if old_grouped:
                _ok, errors = await self._call_outputs("unjoin", old_outputs[1:])
                if errors:
                    raise SourceError("GROUP_UNJOIN_FAILED", "Không tách được nhóm loa cũ: " + "; ".join(errors))
            for x in old_outputs:
                self._owned_outputs.pop(x, None)
        self.last_playback_error = ""
        self.queue = [x for x in (queue or []) if x in self.tracks] or self.ordered_queue()
        self._set_state(track_id=track_id, outputs=[], grouped=False,
                        playing=True, position=0, stopped=False)
        return {"outputs": [], "failures": [], "grouped": False}

    async def play(self, track_id, output="", queue=None, outputs=None, grouped=False):
        if track_id not in self.tracks:
            raise SourceError("TRACK_NOT_FOUND", "Bài nhạc không còn trong thư viện.")
        if outputs is None and output:
            outputs = [output]
        targets = self._validate_outputs(outputs)
        grouped = bool(grouped and len(targets) > 1)
        async with self._play_lock:
            self._cancel_pending_play(notify=False)  # New explicit Play replaces old reservation.
            busy = {x: reason for x in targets if (reason := self._speaker_busy_reason(x))}
            if not busy:
                return await self._play_now(track_id, targets, queue, grouped)
            # Non-grouped speakers play independently; never take over busy speakers.
            # A native group has to become entirely available before we join it.
            ready = [] if grouped else [x for x in targets if x not in busy]
            pending_outputs = list(targets) if grouped else list(busy)
            if ready:
                result = await self._play_now(track_id, ready, queue, False)
            else:
                result = {"outputs": [], "failures": [], "grouped": False}
            now = time.time()
            self._pending_play = {"token": uuid4().hex, "track_id": track_id,
                "outputs": pending_outputs, "grouped": grouped,
                "queue": [x for x in (queue or []) if x in self.tracks] or self.ordered_queue(),
                "deadline": time.monotonic() + 600, "expires_at": now + 600}
            self._pending_worker_task = self._spawn(self._run_pending_play(self._pending_play),
                                                    "media_player_cloud_pending_speakers")
            result.update({"queued": pending_outputs, "busy_reasons": busy, "expires_at": now + 600})
            _LOGGER.info("AURA waiting for speakers %s (max 10 min), track=%s",
                         pending_outputs, track_id)
            self.notify()
            return result

    async def _run_pending_play(self, request):
        """Wake on state_changed, with a bounded periodic fallback. No HA startup I/O."""
        try:
            while self._pending_play is request and not self._stopping:
                # Clear before evaluating availability: HA state events arriving
                # during async service calls must not be lost.
                self._pending_wakeup.clear()
                async with self._play_lock:
                    if self._pending_play is not request:
                        return
                    remaining = request["deadline"] - time.monotonic()
                    if remaining <= 0:
                        waiting = list(request["outputs"])
                        self._pending_play = None
                        self.last_playback_error = "Hết thời gian chờ 10 phút: " + ", ".join(waiting)
                        _LOGGER.warning("AURA pending playback timed out: %s", waiting)
                        self.notify()
                        return
                    ready = [x for x in request["outputs"] if not self._speaker_busy_reason(x)]
                    if request["grouped"]:
                        if len(ready) == len(request["outputs"]):
                            # Native multiroom is atomic: start only when all members are free.
                            self._pending_play = None
                            try:
                                await self._play_now(request["track_id"], request["outputs"],
                                                     request["queue"], True)
                            except SourceError as err:
                                self.last_playback_error = f"Loa hết bận nhưng không phát được: {err}"
                                self.notify()
                            return
                    elif ready:
                        track_id = request["track_id"]
                        if (self.current_track_id != track_id or self.stopped
                                or self.playback_mode != "speakers"):
                            # Different song/mode: replace the previous AURA session
                            # safely, rather than mixing two songs across outputs.
                            try:
                                result = await self._play_now(track_id, ready, request["queue"], False)
                                successful, failed = result["outputs"], result["failures"]
                            except SourceError as err:
                                successful, failed = [], [str(err)]
                        else:
                            mime = self.tracks[track_id].get("mime") or "audio/mpeg"
                            url = self.accessible_base_url() + self.signed_path(track_id)
                            successful, failed = await self._call_outputs("play_media", ready,
                                {"media_content_id": url, "media_content_type": mime})
                            if successful:
                                for x in successful:
                                    self._owned_outputs[x] = track_id
                                combined = list(dict.fromkeys([*self.selected_outputs, *successful]))
                                # No new track generation / restart for speakers
                                # already playing the same song.
                                self._set_state(outputs=combined, grouped=False,
                                                playing=True, stopped=False)
                        if failed:
                            self.last_playback_error = "Loa không phát được sau khi hết bận: " + "; ".join(failed)
                        request["outputs"] = [x for x in request["outputs"] if x not in ready]
                        if not request["outputs"]:
                            self._pending_play = None
                        self.notify()
                        if not request["outputs"]:
                            return
                # State events wake immediately; a low-frequency fallback
                # handles receivers that fail to send state changes.
                remaining = request["deadline"] - time.monotonic()
                if remaining <= 0:
                    continue
                try:
                    await asyncio.wait_for(self._pending_wakeup.wait(), min(15.0, remaining))
                except asyncio.TimeoutError:
                    pass
        except asyncio.CancelledError:
            raise
        except Exception:
            _LOGGER.exception("Queued AURA speaker playback failed")
            if self._pending_play is request:
                self._pending_play = None
                self.last_playback_error = "Lỗi khi chờ loa; xem nhật ký Home Assistant."
                self.notify()

    async def control(self, action, value=None, expected_track_id="", outputs=None):
        if action == "stop":
            # Stop cancels every queued Play even if no session is active yet.
            self._cancel_pending_play()
        if action in ("shuffle", "repeat"):
            if action == "shuffle":
                self.shuffle = bool(value)
            elif value in ("off", "all", "one"):
                self.repeat = value
            else:
                raise SourceError("INVALID_REPEAT", "Chế độ lặp không hợp lệ.")
            self.save()
            self.notify()
            return
        if action == "resume" and (self.stopped or not self.current_track_id):
            track_id = self.current_track_id if self.current_track_id in self.tracks else self.last_played_track_id
            if track_id not in self.tracks:
                raise SourceError("QUEUE_EMPTY", "Không có bài hát cuối để phát lại.")
            await self.play(track_id, queue=self.queue or self.ordered_queue(),
                            outputs=list(self.selected_outputs), grouped=self.grouped)
            return
        if action in ("next", "previous", "ended"):
            async with self._queue_lock:
                if action == "ended" and expected_track_id != self.current_track_id:
                    return  # Ignore duplicate ended events from multiple open browsers.
                if action == "ended" and not self.playing:
                    return
                if action == "ended" and self.repeat == "one":
                    # Sending play_media is essential for ended Cast/DLNA streams.
                    if (self._ended_guard_track == self.current_track_id
                            and time.monotonic() < self._ended_guard_until):
                        return
                    self._ended_guard_track = self.current_track_id
                    self._ended_guard_until = time.monotonic() + 2.5
                    await self.play(self.current_track_id, queue=self.queue or self.ordered_queue(),
                                    outputs=list(self.selected_outputs), grouped=self.grouped)
                    return
                if not self.queue or self.current_track_id not in self.queue:
                    self.queue = self.ordered_queue()
                if not self.queue or self.current_track_id not in self.queue:
                    raise SourceError("QUEUE_EMPTY", "Chưa có danh sách đang phát.")
                idx = self.queue.index(self.current_track_id)
                if action == "ended" and idx == len(self.queue) - 1 and self.repeat == "off":
                    self._set_state(playing=False, position=0, stopped=True)
                    return
                if self.shuffle and len(self.queue) > 1:
                    choices = [x for x in self.queue if x != self.current_track_id]
                    nxt = secrets.choice(choices)
                else:
                    nxt = self.queue[(idx + (-1 if action == "previous" else 1)) % len(self.queue)]
                await self.play(nxt, queue=self.queue, outputs=list(self.selected_outputs), grouped=self.grouped)
            return
        if not self.current_track_id and action == "stop":
            self._set_state(playing=False, position=0, stopped=True)
            return
        if not self.current_track_id and action not in ("volume", "mute"):
            raise SourceError("QUEUE_EMPTY", "Chưa chọn bài hát để điều khiển.")
        service_map = {"pause": "media_pause", "resume": "media_play", "stop": "media_stop",
                       "seek": "media_seek", "volume": "volume_set", "mute": "volume_mute"}
        if action not in service_map:
            raise SourceError("INVALID_ACTION", "Thao tác điều khiển không được hỗ trợ.")
        # The UI may select speakers before starting a track. Explicit targets
        # allow volume/mute to work immediately, without changing playback mode.
        if outputs is not None and action not in ("volume", "mute"):
            raise SourceError("INVALID_OUTPUTS", "Output override is only available for volume and mute.")
        targets = self._validate_outputs(outputs) if outputs is not None else list(self.selected_outputs)
        if action == "volume":
            try:
                level = float(value)
            except (ValueError, TypeError) as exc:
                raise SourceError("INVALID_VOLUME", "Volume must be a number between 0 and 1.") from exc
            if not math.isfinite(level) or not 0 <= level <= 1:
                raise SourceError("INVALID_VOLUME", "Volume must be a finite number between 0 and 1.")
        if targets:
            if action == "volume":
                data = {"volume_level": level}
                target_list = targets
            elif action == "mute":
                data = {"is_volume_muted": bool(value)}
                target_list = targets
            elif action == "seek":
                data = {"seek_position": max(0.0, float(value))}
                target_list = targets[:1] if self.grouped else targets
            else:
                data = {}
                target_list = targets[:1] if self.grouped else targets
            # External apps may take over a speaker while an AURA session is
            # selected. Never stop/pause/seek somebody else's active media.
            if action in ("stop", "pause", "resume", "seek"):
                target_list = [x for x in target_list if not self._speaker_busy_reason(x)]
            successes, failed = await self._call_outputs(service_map[action], target_list, data)
            if failed:
                self.last_playback_error = "; ".join(failed)
                self.notify()
                raise SourceError("SPEAKER_CONTROL_FAILED", "Cannot control speaker(s): " + "; ".join(failed))
            self.last_playback_error = ""
        elif action == "volume":
            self.browser_volume = level
            self.save()
        elif action == "mute":
            self.browser_muted = bool(value)
            self.save()
        if action == "pause":
            self._set_state(playing=False)
        elif action == "stop":
            self._set_state(playing=False, position=0, stopped=True)
        elif action == "resume":
            self._set_state(playing=True, stopped=False)
        elif action == "seek":
            self._set_state(position=max(0.0, float(value)))
        elif action in ("volume", "mute"):
            self.notify()

    def update_audio_settings(self, value):
        """Persist one compact shared sound profile with existing delayed Store writes.

        No network requests, library rescan or extra storage reads are performed.
        """
        settings = validate_audio_settings(value)
        if settings == self.audio_settings:
            return dict(self.audio_settings)
        self.audio_settings = settings
        # Only the small profile file is serialized for interactive EQ changes.
        self.audio_store.async_delay_save(self._audio_snapshot, 2)
        self.notify()
        return dict(self.audio_settings)

    def favorite(self, track_id, fav):
        if track_id not in self.tracks:
            raise SourceError("TRACK_NOT_FOUND", "Bài hát không còn tồn tại.")
        self.tracks[track_id]["favorite"] = bool(fav)
        self.save()
        self.notify(catalog=True)

    def status(self):
        now_track = self.tracks.get(self.current_track_id)
        speaker_states = {s["entity_id"]: s["state"] for s in self.outputs}
        if self.stopped:
            playing = False
        elif self.playback_mode == "speakers" and self.current_track_id:
            participating = [speaker_states.get(x, "unknown") for x in self.selected_outputs]
            if any(x == "playing" for x in participating):
                playing = True
            elif participating and all(x in ("paused", "idle", "off", "unavailable") for x in participating):
                playing = False
            else:
                playing = self.playing
        else:
            playing = self.playing
        last_track = self.tracks.get(self.last_played_track_id)
        return {"sources": self.public_sources(), "outputs": self.outputs,
                "current_track": self.public_track(now_track) if now_track else None,
                "last_played_track": self.public_track(last_track) if last_track else None,
                "selected_output": self.selected_output, "selected_outputs": self.selected_outputs,
                "requested_outputs": list(dict.fromkeys([*self.selected_outputs,
                    *(self._pending_play["outputs"] if self._pending_play else [])])),
                "playback_mode": self.playback_mode, "grouped": self.grouped,
                "requested_grouped": self._pending_play["grouped"] if self._pending_play else self.grouped,
                "position": self._current_position(), "position_updated_at": time.time(),
                "playing": playing, "stopped": self.stopped,
                "repeat": self.repeat, "shuffle": self.shuffle,
                "browser_volume": self.browser_volume, "browser_muted": self.browser_muted,
                "audio_settings": dict(self.audio_settings, gains=list(self.audio_settings["gains"])),
                "revision": self.revision, "catalog_revision": self.catalog_revision,
                "playback_error": self.last_playback_error,
                "pending_play": ({"track_id": self._pending_play["track_id"],
                    "track_title": self.tracks.get(self._pending_play["track_id"], {}).get("title", ""),
                    "outputs": list(self._pending_play["outputs"]),
                    "grouped": self._pending_play["grouped"],
                    "expires_at": self._pending_play["expires_at"],
                    "reasons": {x: self._speaker_busy_reason(x) for x in self._pending_play["outputs"]}}
                    if self._pending_play else None),
                "total_tracks": len(self.tracks), "folders": self.folders(),
                "version": "0.14.0"}
