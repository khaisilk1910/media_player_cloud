"""Virtual Home Assistant player that delegates to a configured speaker."""
from __future__ import annotations

from datetime import datetime, timezone
import logging

from homeassistant.components.media_player import (
    BrowseError, BrowseMedia, MediaClass, MediaPlayerDeviceClass,
    MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState, MediaType,
)
from homeassistant.core import callback

from .const import DOMAIN
from .sources import SourceError

_LOGGER = logging.getLogger(__name__)
FEATURES = (
    MediaPlayerEntityFeature.PLAY | MediaPlayerEntityFeature.PAUSE |
    MediaPlayerEntityFeature.STOP | MediaPlayerEntityFeature.PLAY_MEDIA |
    MediaPlayerEntityFeature.NEXT_TRACK | MediaPlayerEntityFeature.PREVIOUS_TRACK |
    MediaPlayerEntityFeature.SEEK | MediaPlayerEntityFeature.VOLUME_SET |
    MediaPlayerEntityFeature.VOLUME_MUTE | MediaPlayerEntityFeature.SHUFFLE_SET |
    MediaPlayerEntityFeature.REPEAT_SET | MediaPlayerEntityFeature.BROWSE_MEDIA
)


async def async_setup_entry(hass, entry, async_add_entities):
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MediaPlayerCloudEntity(manager)])


class MediaPlayerCloudEntity(MediaPlayerEntity):
    _attr_has_entity_name = True
    _attr_name = "Player"
    _attr_icon = "mdi:cloud-music"
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_supported_features = FEATURES

    def __init__(self, manager):
        self.manager = manager
        self._attr_unique_id = f"{DOMAIN}_{manager.entry.entry_id}"
        self._attr_device_info = {"identifiers": {(DOMAIN, manager.entry.entry_id)},
                                  "name": manager.entry.title, "manufacturer": "Media Player Cloud",
                                  "model": "AURA Cloud Bridge"}
        self._on_change = None

    async def async_added_to_hass(self):
        self._on_change = self.manager.subscribe(self._refresh)
        self.async_on_remove(self._on_change)

    @callback
    def _refresh(self):
        self.async_write_ha_state()

    @property
    def state(self):
        if not self.manager.current_track_id or self.manager.stopped:
            return MediaPlayerState.IDLE
        # One authoritative session, including browser clients and multiroom output.
        return MediaPlayerState.PLAYING if self.manager.status()["playing"] else MediaPlayerState.PAUSED

    @property
    def media_title(self):
        track = self.manager.tracks.get(self.manager.current_track_id)
        return track["title"] if track else None

    @property
    def media_artist(self):
        track = self.manager.tracks.get(self.manager.current_track_id)
        return track["artist"] if track else None

    @property
    def media_content_id(self):
        return self.manager.current_track_id or None

    @property
    def media_content_type(self):
        return "music"

    @property
    def media_image_url(self):
        track = self.manager.tracks.get(self.manager.current_track_id)
        if not track:
            return None
        return (self.manager.public_track(track).get("cover_url")
                or self.manager.default_cover_url(track))

    @property
    def media_duration(self):
        output = self.hass.states.get(self.manager.selected_output) if self.manager.selected_output else None
        return output.attributes.get("media_duration") if output else None

    @property
    def media_position(self):
        return self.manager._current_position() if self.manager.current_track_id else None

    @property
    def media_position_updated_at(self):
        return datetime.fromtimestamp(self.manager.position_updated_at, timezone.utc)

    @property
    def volume_level(self):
        levels = []
        for entity_id in self.manager.selected_outputs:
            state = self.hass.states.get(entity_id)
            if state and isinstance(state.attributes.get("volume_level"), (int, float)):
                levels.append(state.attributes["volume_level"])
        return sum(levels) / len(levels) if levels else (None if self.manager.selected_outputs else self.manager.browser_volume)

    @property
    def is_volume_muted(self):
        if self.manager.selected_outputs:
            states = [self.hass.states.get(x) for x in self.manager.selected_outputs]
            values = [x.attributes.get("is_volume_muted") for x in states if x is not None]
            return all(values) if values else None
        return self.manager.browser_muted

    @property
    def shuffle(self):
        return self.manager.shuffle

    @property
    def repeat(self):
        return self.manager.repeat

    @property
    def extra_state_attributes(self):
        return {"output_speaker": self.manager.selected_output,
                "output_speakers": list(self.manager.selected_outputs),
                "multiroom_grouped": self.manager.grouped,
                "playback_mode": self.manager.playback_mode,
                "source_count": len(self.manager.sources),
                "track_count": len(self.manager.tracks)}

    async def async_play_media(self, media_type, media_id, **kwargs):
        if media_id in self.manager.tracks:
            await self.manager.play(media_id)
            return
        if isinstance(media_id, str) and media_id.startswith("source:"):
            source_id = media_id.partition(":")[2]
            queue = self.manager.ordered_queue(source_id=source_id)
        elif isinstance(media_id, str) and media_id.startswith("folder:"):
            _prefix, source_id, folder = media_id.split(":", 2)
            queue = self.manager.ordered_queue(source_id=source_id, folder=folder)
        else:
            raise BrowseError("Unknown Media Player Cloud content")
        if not queue:
            raise BrowseError("The selected folder contains no audio tracks")
        await self.manager.play(queue[0], queue=queue)

    async def async_browse_media(self, media_content_type=None, media_content_id=None):
        """Expose indexed sources, nested folders and songs in HA Media Browser.

        Use cached metadata only: never scan NAS or cloud during an open dialog.
        """
        media_id = media_content_id or "aura_root"
        if media_id == "aura_root":
            children = [BrowseMedia(
                media_class=MediaClass.DIRECTORY,
                media_content_id=f"source:{src['id']}", media_content_type="aura_source",
                title=src.get("name", "Music source"), can_play=False, can_expand=True,
            ) for src in self.manager.public_sources()]
            return BrowseMedia(media_class=MediaClass.DIRECTORY,
                media_content_id="aura_root", media_content_type=MediaType.MUSIC,
                title="AURA Music Library", can_play=False, can_expand=True,
                children=children)

        if media_id.startswith("source:"):
            source_id = media_id.partition(":")[2]
            folder = ""
        elif media_id.startswith("folder:"):
            _prefix, source_id, folder = media_id.split(":", 2)
        else:
            raise BrowseError("Unknown Media Player Cloud folder")
        if source_id not in self.manager.sources:
            raise BrowseError("Music source does not exist")
        tracks = [t for t in self.manager.tracks.values() if t.get("source_id") == source_id]
        direct_files = []
        subfolders = set()
        for track in tracks:
            path = track.get("folder", "") or ""
            if folder:
                if path == folder:
                    direct_files.append(track)
                elif path.startswith(folder + "/"):
                    subfolders.add(path[len(folder)+1:].split("/", 1)[0])
            elif path:
                subfolders.add(path.split("/", 1)[0])
            else:
                direct_files.append(track)
        children = [BrowseMedia(media_class=MediaClass.DIRECTORY,
                    media_content_id=f"folder:{source_id}:{folder + '/' if folder else ''}{name}",
                    media_content_type="aura_folder", title=name,
                    can_play=False, can_expand=True)
                    for name in sorted(subfolders, key=str.casefold)]
        for track in sorted(direct_files, key=lambda t: t["title"].casefold()):
            children.append(BrowseMedia(media_class=MediaClass.TRACK,
                media_content_id=track["id"], media_content_type=MediaType.MUSIC,
                title=track["title"], can_play=True, can_expand=False,
                thumbnail=self.manager.signed_path(track["id"], "cover") if track.get("cover_id") else None))
        # Avoid sending thousands of songs in one HA browse response.
        count = len(children)
        children = children[:300]
        title = (folder.rsplit("/", 1)[-1] if folder else self.manager.sources[source_id]["name"])
        return BrowseMedia(media_class=MediaClass.DIRECTORY,
            media_content_id=media_id, media_content_type="aura_folder",
            title=title, can_play=False, can_expand=True,
            children=children, not_shown=max(0, count-300))

    async def async_media_play(self):
        if self.manager.stopped and self.manager.current_track_id:
            await self.manager.play(
                self.manager.current_track_id,
                outputs=list(self.manager.selected_outputs),
                grouped=self.manager.grouped,
                queue=self.manager.queue,
            )
        else:
            await self.manager.control("resume")

    async def async_media_pause(self):
        await self.manager.control("pause")

    async def async_media_stop(self):
        await self.manager.control("stop")

    async def async_media_next_track(self):
        await self.manager.control("next")

    async def async_media_previous_track(self):
        await self.manager.control("previous")

    async def async_media_seek(self, position):
        await self.manager.control("seek", position)

    async def async_set_volume_level(self, volume):
        await self.manager.control("volume", volume)

    async def async_mute_volume(self, mute):
        await self.manager.control("mute", mute)

    async def async_set_shuffle(self, shuffle):
        await self.manager.control("shuffle", shuffle)

    async def async_set_repeat(self, repeat):
        await self.manager.control("repeat", repeat)
