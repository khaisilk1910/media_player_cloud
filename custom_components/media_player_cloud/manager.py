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


class CloudManager:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.sources: dict[str, dict] = {}
        self.tracks: dict[str, dict] = {}
        self.selected_output = ""  # Backwards-compatible primary speaker.
        self.selected_outputs: list[str] = []
        self.grouped = False
        self.browser_volume = 0.85
        self.browser_muted = False
        self.playback_mode = "browser"
        self.position = 0.0
        self.position_updated_at = time.time()
        self.shuffle = False
        self.repeat = "off"
        self.revision = 0
        self.catalog_revision = 0
        self.last_playback_error = ""
        self._play_lock = asyncio.Lock()
        self._queue_lock = asyncio.Lock()
        self._unsub_speaker_states = None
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
        saved = await self.store.async_load() or {}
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

        self._unsub_tick = async_track_time_interval(self.hass, self._on_tick, SYNC_TICK)
        # Cached library is usable immediately; no cloud API calls block HA startup.
        self._spawn(self._initial_sync(), "media_player_cloud_initial_sync")
        _LOGGER.info("Media Player Cloud ready from cache: %d sources, %d tracks", len(self.sources), len(self.tracks))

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
        if self._unsub_tick:
            self._unsub_tick()
        if self._unsub_speaker_states:
            self._unsub_speaker_states()
        if self._speaker_notification_handle:
            self._speaker_notification_handle.cancel()
            self._speaker_notification_handle = None
        if self._speaker_end_task and not self._speaker_end_task.done():
            self._speaker_end_task.cancel()
        for task in list(self._tasks):
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        await self.store.async_save(self._snapshot())

    def _snapshot(self):
        return {"sources": list(self.sources.values()), "tracks": list(self.tracks.values()),
                "secret": self.secret, "selected_output": self.selected_output,
                "current_track_id": self.current_track_id,
                "last_played_track_id": self.last_played_track_id,
                "queue": self.queue if len(self.queue) <= 500 else [],
                "selected_outputs": self.selected_outputs, "grouped": self.grouped,
                "position": self.position, "shuffle": self.shuffle, "repeat": self.repeat,
                "browser_volume": self.browser_volume, "browser_muted": self.browser_muted}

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
    def _speaker_state_changed(self, event):
        """Propagate external device play/pause/stop and volume changes to all cards."""
        entity_id = event.data.get("entity_id")
        if entity_id not in self.selected_outputs or not self.current_track_id:
            return
        new_state = event.data.get("new_state")
        if new_state is None:
            return
        previous = event.data.get("old_state")
        # Cast/DLNA sends media-player states, not HTMLMediaElement.ended.
        natural_end = (self.playback_mode == "speakers"
            and entity_id == self.selected_output and previous is not None
            and previous.state == "playing" and new_state.state in ("idle", "off")
            and self.playing and not self.stopped and not self._play_lock.locked())
        if natural_end and (self._speaker_end_task is None or self._speaker_end_task.done()):
            self._speaker_end_task = self._spawn(
                self._confirm_speaker_end(entity_id, self.current_track_id, self._transport_generation),
                "media_player_cloud_speaker_end")
        states = [self.hass.states.get(x) for x in self.selected_outputs]
        playing = any(s is not None and s.state == "playing" for s in states)
        known = any(s is not None and s.state in ("playing", "paused", "idle", "off") for s in states)
        if known:
            if self.playing != playing:
                if not playing:
                    self.position = self._current_position()
                self.playing = playing
                self.position_updated_at = time.time()
        # Speaker attributes can update very frequently. Coalesce them without
        # delaying command-driven updates, which call notify() immediately.
        if self._speaker_notification_handle is None and not self._stopping:
            self._speaker_notification_handle = self.hass.loop.call_later(0.25, self._flush_speaker_notification)

    async def _confirm_speaker_end(self, entity_id, track_id, generation):
        """Avoid mistaking buffering or a deliberate stop for natural completion."""
        await asyncio.sleep(1.1)
        if (self._stopping or self.stopped or self._transport_generation != generation
                or self.current_track_id != track_id or self.playback_mode != "speakers"
                or self.selected_output != entity_id):
            return
        state = self.hass.states.get(entity_id)
        if state is None or state.state not in ("idle", "off"):
            return
        # The receiver went idle before we confirmed the end, so restore the
        # transient playing flag solely for the idempotent ended handler.
        self.playing = True
        try:
            await self.control("ended", expected_track_id=track_id)
        except Exception:
            _LOGGER.exception("Unable to advance completed track %s", track_id)
            self._set_state(playing=False, position=0, stopped=True)

    @callback
    def _flush_speaker_notification(self):
        self._speaker_notification_handle = None
        if not self._stopping:
            self.notify()

    def _current_position(self):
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

    async def play(self, track_id, output="", queue=None, outputs=None, grouped=False):
        track = self.tracks.get(track_id)
        if not track:
            raise SourceError("TRACK_NOT_FOUND", "Bài nhạc không còn trong thư viện.")
        if outputs is None and output:
            outputs = [output]
        targets = self._validate_outputs(outputs)
        grouped = bool(grouped and len(targets) > 1)
        async with self._play_lock:
            old_outputs = list(self.selected_outputs) if self.playback_mode == "speakers" else []
            old_grouped = self.grouped
            if targets:
                url = self.accessible_base_url() + self.signed_path(track_id)
                mime = track.get("mime") or "audio/mpeg"
                # Stopping a former group before regrouping prevents stale audio on members.
                if old_grouped and (not grouped or old_outputs != targets):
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
                        raise SourceError("GROUPING_FAILED", f"Không ghép được nhóm multiroom từ {leader}: {type(ex).__name__}. Hãy bỏ tùy chọn Đồng bộ nhóm hoặc chọn loa cùng hệ sinh thái.") from ex
                    successful, failed = await self._call_outputs("play_media", [leader],
                        {"media_content_id": url, "media_content_type": mime})
                    if successful:
                        successful = targets
                else:
                    successful, failed = await self._call_outputs("play_media", targets,
                        {"media_content_id": url, "media_content_type": mime})
                if not successful:
                    raise SourceError("SPEAKER_PLAY_FAILED", "Không loa nào phát được. " + "; ".join(failed) + ". Kiểm tra URL mạng, codec và quyền truy cập.")
                removed = [x for x in old_outputs if x not in successful]
                if removed:
                    await self._call_outputs("media_stop", removed)
                self.last_playback_error = "; ".join(failed)
                self.queue = [x for x in (queue or []) if x in self.tracks] or self.ordered_queue()
                self._set_state(track_id=track_id, outputs=successful, grouped=grouped,
                                playing=True, position=0, stopped=False)
                return {"outputs": successful, "failures": failed, "grouped": grouped}
            # Browser mode: no external speaker should continue the previous session.
            if old_outputs:
                await self._call_outputs("media_stop", old_outputs[:1] if old_grouped else old_outputs)
                if old_grouped:
                    _ok, unjoin_errors = await self._call_outputs("unjoin", old_outputs[1:])
                    if unjoin_errors:
                        raise SourceError("GROUP_UNJOIN_FAILED", "Không tách được nhóm loa cũ: " + "; ".join(unjoin_errors))
            self.last_playback_error = ""
            self.queue = [x for x in (queue or []) if x in self.tracks] or self.ordered_queue()
            self._set_state(track_id=track_id, outputs=[], grouped=False,
                            playing=True, position=0, stopped=False)
            return {"outputs": [], "failures": [], "grouped": False}

    async def control(self, action, value=None, expected_track_id="", outputs=None):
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
                "playback_mode": self.playback_mode, "grouped": self.grouped,
                "position": self._current_position(), "position_updated_at": time.time(),
                "playing": playing, "stopped": self.stopped,
                "repeat": self.repeat, "shuffle": self.shuffle,
                "browser_volume": self.browser_volume, "browser_muted": self.browser_muted,
                "revision": self.revision, "catalog_revision": self.catalog_revision,
                "playback_error": self.last_playback_error,
                "total_tracks": len(self.tracks), "folders": self.folders(),
                "version": "0.11.0"}
