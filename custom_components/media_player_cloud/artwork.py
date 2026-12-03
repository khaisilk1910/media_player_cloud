"""Artwork on demand: source file/tag first, verified catalogue lookup second.

Audio stays on its original NAS/cloud provider. Only small image files are cached.
The resolver does not run during Home Assistant boot or source scans.
"""
from __future__ import annotations

import asyncio
from difflib import SequenceMatcher
import hashlib
import logging
import os
from pathlib import Path
import re
import struct
import time
import unicodedata
from urllib.parse import urlparse, urljoin, quote
from uuid import UUID

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .local_sources import LOCAL_KINDS, open_media_file

_LOGGER = logging.getLogger(__name__)
MAX_IMAGE_BYTES = 1_500_000
MAX_TAG_BYTES = 4_000_000
MAX_CACHE_IMAGES = 350
UNKNOWN_ARTISTS = {"", "khong ro nghe si", "unknown artist", "various artists", "no artist"}



def _image_mime(data: bytes) -> str:
    if len(data) > MAX_IMAGE_BYTES:
        return ""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return ""


def _synchsafe(raw: bytes) -> int:
    return (raw[0] << 21) | (raw[1] << 14) | (raw[2] << 7) | raw[3]


def _id3_apic(data: bytes) -> bytes | None:
    """Read one ID3v2.3/v2.4 APIC image, without decoding any audio frames."""
    if len(data) < 10 or data[:3] != b"ID3" or data[3] not in (3, 4):
        return None
    version = data[3]
    tag_end = min(len(data), 10 + _synchsafe(data[6:10]))
    pos = 10
    if data[5] & 0x40 and pos + 4 <= tag_end:
        n = _synchsafe(data[pos:pos+4]) if version == 4 else int.from_bytes(data[pos:pos+4], "big")
        pos += n if version == 3 else 4 + n
    while pos + 10 <= tag_end:
        fid = data[pos:pos+4]
        if fid == b"\0\0\0\0":
            break
        size = _synchsafe(data[pos+4:pos+8]) if version == 4 else int.from_bytes(data[pos+4:pos+8], "big")
        flags = data[pos+8:pos+10]
        start = pos + 10
        pos = start + size
        if size <= 0 or pos > tag_end:
            break
        if fid != b"APIC" or flags[1] & 0x0C:
            continue
        body = data[start:pos]
        if len(body) < 6:
            continue
        mime_end = body.find(b"\0", 1, 100)
        if mime_end == -1 or mime_end + 2 >= len(body):
            continue
        encoding = body[0]
        desc_start = mime_end + 2
        if encoding in (1, 2):
            desc_end = body.find(b"\0\0", desc_start)
            image_start = desc_end + 2 if desc_end >= 0 else -1
        else:
            desc_end = body.find(b"\0", desc_start)
            image_start = desc_end + 1 if desc_end >= 0 else -1
        if image_start < 0:
            continue
        image = body[image_start:]
        if _image_mime(image):
            return image
    return None


def _flac_picture(data: bytes) -> bytes | None:
    if not data.startswith(b"fLaC"):
        return None
    pos = 4
    while pos + 4 <= len(data):
        header = data[pos]
        size = int.from_bytes(data[pos+1:pos+4], "big")
        pos += 4
        end = pos + size
        if end > len(data):
            break
        if header & 0x7F == 6:
            body = data[pos:end]
            try:
                offset = 4  # picture type
                mime_length = struct.unpack_from(">I", body, offset)[0]
                offset += 4 + mime_length
                desc_length = struct.unpack_from(">I", body, offset)[0]
                offset += 4 + desc_length + 16  # width, height, depth, colors
                image_length = struct.unpack_from(">I", body, offset)[0]
                offset += 4
                if image_length <= MAX_IMAGE_BYTES and offset + image_length <= len(body):
                    image = body[offset:offset+image_length]
                    if _image_mime(image):
                        return image
            except (struct.error, ValueError, IndexError):
                pass
        pos = end
        if header & 0x80:
            break
    return None


def extract_embedded_cover(source: dict, track: dict, allowed_roots) -> bytes | None:
    """Safely inspect just the file's leading metadata from a local/NAS source."""
    name = str(track.get("name", "")).lower()
    if not name.endswith((".mp3", ".flac")):
        return None
    fd = open_media_file(source, track["file_id"], allowed_roots)
    try:
        head = os.pread(fd, 10, 0)
        if name.endswith(".mp3") and head.startswith(b"ID3"):
            length = min(MAX_TAG_BYTES, _synchsafe(head[6:10]) + 10)
        elif name.endswith(".flac"):
            length = MAX_TAG_BYTES
        else:
            return None
        data = os.pread(fd, length, 0)
        return _id3_apic(data) if name.endswith(".mp3") else _flac_picture(data)
    finally:
        os.close(fd)


def _trusted_download_redirect(url: str, kind: str) -> bool:
    """Cloud providers' content download hosts, never a user-controlled URL."""
    try:
        p = urlparse(url)
        host = (p.hostname or "").lower()
        if p.scheme != "https" or p.username or p.password or p.port not in (None, 443):
            return False
        if kind == "google_drive":
            from .http import _trusted_google_download_url
            return _trusted_google_download_url(url)
        return (host.endswith(".sharepoint.com") or host.endswith(".1drv.com") or
                host.endswith(".onedrive.com") or host.endswith(".storage.live.com") or
                host == "onedrive.live.com" or host.endswith(".blob.core.windows.net"))
    except ValueError:
        return False


async def _remote_prefix(session, source: dict, track: dict, length: int) -> bytes:
    """Fetch only a byte-range prefix of a cloud file. Never cache audio bytes."""
    kind = source["kind"]
    headers = {"Accept": "*/*", "Range": f"bytes=0-{length-1}"}
    file_id = track["file_id"]
    if kind == "google_drive" and not source.get("api_key"):
        from .http import _google_public_stream
        async with _google_public_stream(session, file_id, headers) as response:
            if response.status not in (200, 206) or "text/html" in response.headers.get("Content-Type", "").lower():
                return b""
            return await response.content.read(length)
    if kind == "google_drive":
        url = f"https://www.googleapis.com/drive/v3/files/{quote(file_id, safe='')}"
        params = {"alt": "media", "key": source["api_key"]}
        resource_key = track.get("resource_key", "")
        if resource_key:
            headers["X-Goog-Drive-Resource-Keys"] = f"{file_id}/{resource_key}"
    elif kind == "onedrive":
        drive_id = track.get("drive_id", "")
        url = f"https://graph.microsoft.com/v1.0/drives/{quote(drive_id, safe='')}/items/{quote(file_id, safe='')}/content"
        params = None
        headers["Authorization"] = f"Bearer {source['access_token']}"
    else:
        return b""
    for _ in range(5):
        async with session.get(url, params=params, headers=headers,
                               timeout=ClientTimeout(total=15), allow_redirects=False) as response:
            if response.status in (301, 302, 303, 307, 308):
                next_url = urljoin(url, response.headers.get("Location", ""))
                if not _trusted_download_redirect(next_url, kind):
                    return b""
                url, params = next_url, None
                headers.pop("Authorization", None)  # Never forward bearer token to redirected hosts.
                headers.pop("X-Goog-Drive-Resource-Keys", None)
                continue
            if response.status not in (200, 206):
                return b""
            if "text/html" in response.headers.get("Content-Type", "").lower():
                return b""
            return await response.content.read(length)
    return b""


async def extract_remote_cover(session, source: dict, track: dict) -> bytes | None:
    name = str(track.get("name", "")).lower()
    if not name.endswith((".mp3", ".flac")):
        return None
    prefix = await _remote_prefix(session, source, track, 65536)
    if name.endswith(".mp3"):
        if len(prefix) < 10 or not prefix.startswith(b"ID3"):
            return None
        length = _synchsafe(prefix[6:10]) + 10
        if length > MAX_TAG_BYTES:
            return None
        if length > len(prefix):
            prefix = await _remote_prefix(session, source, track, length)
        return _id3_apic(prefix)
    if prefix.startswith(b"fLaC"):
        if _flac_picture(prefix):
            return _flac_picture(prefix)
        prefix = await _remote_prefix(session, source, track, 1_000_000)
        return _flac_picture(prefix)
    return None


def _simplify(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value or "").casefold().replace("đ", "d"))
    value = "".join(char for char in value if not unicodedata.combining(char))
    return " ".join(re.findall(r"[a-z0-9]+", value))


def _similar(a: str, b: str) -> float:
    x, y = _simplify(a), _simplify(b)
    if not x or not y:
        return 0.0
    return SequenceMatcher(None, x, y).ratio()


def choose_musicbrainz_releases(recordings: list, title: str, artist: str) -> list[str]:
    """Select an unambiguous recording/artist, returning trusted release UUIDs."""
    # Artwork for recordings without verified artist metadata is ambiguous.
    # Keep bundled default cover rather than guessing from a song title.
    actual_artist = _simplify(artist) not in UNKNOWN_ARTISTS
    if not actual_artist or len(_simplify(title)) < 4:
        return []
    candidates = []
    for item in recordings:
        if not isinstance(item, dict):
            continue
        title_score = _similar(title, item.get("title", ""))
        if title_score < 0.96:
            continue
        credit = " ".join(c.get("name", "") for c in item.get("artist-credit", []) if isinstance(c, dict))
        artist_score = _similar(artist, credit) if actual_artist else 1.0
        if artist_score < 0.92:
            continue
        ids = []
        for release in item.get("releases", [])[:5]:
            candidate = release.get("id") if isinstance(release, dict) else None
            try:
                if candidate:
                    ids.append(str(UUID(candidate)))
            except (TypeError, ValueError, AttributeError):
                pass
        if ids:
            candidates.append((title_score * .75 + artist_score * .25, _simplify(credit), ids))
    if not candidates:
        return []
    candidates.sort(key=lambda candidate: candidate[0], reverse=True)
    # A title alone (e.g. "Bình Yên") could refer to unrelated recordings.
    if len(candidates) > 1 and candidates[0][1] != candidates[1][1] and candidates[0][0] - candidates[1][0] < .08:
        return []
    return list(dict.fromkeys(candidates[0][2]))[:3]


def _trusted_cover_redirect(url: str) -> bool:
    try:
        p = urlparse(url)
        host = (p.hostname or "").lower()
        return (p.scheme == "https" and p.username is None and p.password is None and
                p.port in (None, 443) and not p.fragment and
                (host == "coverartarchive.org" or host == "archive.org" or host.endswith(".archive.org")))
    except ValueError:
        return False


def _cache_image(root: Path, digest: str, data: bytes, mime: str) -> None:
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    suffix = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[mime]
    path = root / f"{digest}.{suffix}"
    temp = root / f".{digest}.{suffix}.{os.getpid()}.tmp"
    with open(temp, "wb") as handle:
        os.fchmod(handle.fileno(), 0o600)
        handle.write(data)
    os.replace(temp, path)


class ArtworkResolver:
    def __init__(self, manager):
        self.manager = manager
        self.store = Store(manager.hass, 1, f"{DOMAIN}.artwork.{manager.entry.entry_id}")
        self.cache_dir = Path(manager.hass.config.path(".storage", f"{DOMAIN}_artwork", manager.entry.entry_id))
        self.index: dict[str, dict] = {}
        self.inflight: set[str] = set()
        self._lookup_lock = asyncio.Lock()
        self._last_lookup = 0.0

    async def async_start(self):
        saved = await self.store.async_load() or {}
        index = saved.get("items", {})
        self.index = index if isinstance(index, dict) else {}

    def _signature(self, track: dict) -> str:
        text = "\x00".join(str(track.get(k, "")) for k in ("id", "modified", "size", "title", "artist", "cover_id", "cover_modified"))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:28]

    def _entry(self, track: dict) -> dict | None:
        item = self.index.get(track["id"])
        if item and item.get("sig") == self._signature(track) and item.get("expires", 0) > time.time():
            return item
        return None

    def image_file(self, track: dict) -> tuple[Path, str] | None:
        item = self._entry(track)
        if not item or item.get("status") != "image":
            return None
        key = item.get("key", "")
        mime = item.get("mime", "")
        if not re.fullmatch(r"[0-9a-f]{40}", key) or mime not in ("image/jpeg", "image/png", "image/webp"):
            return None
        ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[mime]
        return self.cache_dir / f"{key}.{ext}", mime

    def schedule(self, track: dict):
        tid = track["id"]
        if tid in self.inflight or self._entry(track) or self.manager._stopping:
            return
        self.inflight.add(tid)

        async def run():
            try:
                await self.ensure(dict(track))
            except asyncio.CancelledError:
                raise
            except Exception:
                _LOGGER.exception("Artwork lookup unexpectedly failed track=%s", hashlib.sha256(tid.encode()).hexdigest()[:10])
            finally:
                self.inflight.discard(tid)
        self.manager._spawn(run(), f"media_player_cloud_artwork_{hashlib.sha256(tid.encode()).hexdigest()[:10]}")

    async def ensure(self, track: dict):
        if self._entry(track) or self.manager.tracks.get(track["id"]) is None:
            return
        image = None
        provider = ""
        source = self.manager.sources.get(track.get("source_id"))
        if not source:
            return
        if source["kind"] in LOCAL_KINDS:
            try:
                image = await self.manager.hass.async_add_executor_job(
                    extract_embedded_cover, dict(source), track, self.manager.media_roots)
                if image:
                    provider = "embedded"
            except Exception as exc:
                _LOGGER.debug("Cannot inspect embedded cover track=%s reason=%s", track["id"][-10:], type(exc).__name__)
        if not image and not track.get("cover_id") and source["kind"] not in LOCAL_KINDS:
            try:
                image = await extract_remote_cover(self.manager.session, source, track)
                if image:
                    provider = "cloud-embedded"
            except (ClientError, asyncio.TimeoutError, ValueError, OSError) as exc:
                _LOGGER.debug("Remote metadata unavailable track=%s type=%s", track["id"][-10:], type(exc).__name__)
        if not image and not track.get("cover_id"):
            try:
                image = await self._online_cover(track)
                if image:
                    provider = "musicbrainz-coverartarchive"
            except (ClientError, asyncio.TimeoutError, ValueError) as exc:
                _LOGGER.info("MusicBrainz artwork lookup unavailable track=%s type=%s", track["id"][-10:], type(exc).__name__)
                await self._record(track, None, "retry", time.time() + 300)
                return
        expires = time.time() + (180 * 86400 if image or track.get("cover_id") else 86400)
        await self._record(track, image, provider or ("source" if track.get("cover_id") else "not-found"), expires)

    async def _online_cover(self, track: dict) -> bytes | None:
        title = track.get("title", "")
        artist = track.get("artist", "")
        if len(_simplify(title)) < 4 or _simplify(artist) in UNKNOWN_ARTISTS:
            return None
        def literal(value):
            # No user-supplied Lucene syntax or operators enter the query.
            return re.sub(r"[+!(){}\[\]^\"~*?:\\/|&]", " ", str(value))[:110].strip()
        query = f'recording:"{literal(title)}"'
        if _simplify(artist) not in UNKNOWN_ARTISTS:
            query += f' AND artist:"{literal(artist)}"'
        async with self._lookup_lock:
            # MusicBrainz requires <= 1 request/second; use a 2-second cushion.
            wait = max(0.0, 2.0 - (time.monotonic() - self._last_lookup)) if self._last_lookup else 0.0
            if wait:
                await asyncio.sleep(wait)
            self._last_lookup = time.monotonic()
            async with self.manager.session.get(
                "https://musicbrainz.org/ws/2/recording/",
                params={"query": query, "fmt": "json", "limit": "12"},
                headers={"User-Agent": "MediaPlayerCloud/0.11.0 (https://github.com/khaisilk1910/media_player_cloud)",
                         "Accept": "application/json"},
                timeout=ClientTimeout(total=15), allow_redirects=False) as response:
                if response.status != 200:
                    if response.status in (429, 500, 502, 503, 504):
                        raise ValueError(f"MusicBrainz metadata HTTP {response.status}")
                    return None
                payload = await response.content.read(220_001)
                if len(payload) > 220_000:
                    return None
                import json
                recordings = json.loads(payload).get("recordings", [])
            releases = choose_musicbrainz_releases(recordings, title, artist)
            for release_id in releases:
                url = f"https://coverartarchive.org/release/{release_id}/front-500"
                for _ in range(5):
                    if not _trusted_cover_redirect(url):
                        break
                    async with self.manager.session.get(
                        url, timeout=ClientTimeout(total=15), allow_redirects=False) as response:
                        if response.status in (301, 302, 303, 307, 308):
                            url = urljoin(url, response.headers.get("Location", ""))
                            continue
                        if response.status in (404, 400, 406):
                            break
                        if response.status in (429, 500, 502, 503, 504):
                            raise ValueError(f"Cover Art Archive HTTP {response.status}")
                        if response.status != 200:
                            break
                        if int(response.headers.get("Content-Length", "0")) > MAX_IMAGE_BYTES:
                            break
                        data = await response.content.read(MAX_IMAGE_BYTES + 1)
                        if _image_mime(data):
                            return data
                        break
            return None

    async def _record(self, track: dict, image: bytes | None, provider: str, expires: float):
        current = self.manager.tracks.get(track["id"])
        if not current or self._signature(current) != self._signature(track):
            return  # A different track or updated source must never receive stale artwork.
        entry = {"sig": self._signature(track), "status": "none", "expires": expires,
                 "provider": provider, "updated": time.time()}
        if image:
            mime = _image_mime(image)
            if mime:
                digest = hashlib.sha256((track["id"] + self._signature(track)).encode()).hexdigest()[:40]
                await self.manager.hass.async_add_executor_job(_cache_image, self.cache_dir, digest, image, mime)
                entry.update(status="image", key=digest, mime=mime)
        self.index[track["id"]] = entry
        if len(self.index) > MAX_CACHE_IMAGES:
            await self._prune()
        self.store.async_delay_save(lambda: {"items": self.index}, 3)
        if entry["status"] == "image":
            self.manager.notify()  # Push the artwork to every open dashboard.
            _LOGGER.info("Track artwork resolved via %s", provider)

    async def _prune(self):
        keep = sorted(self.index, key=lambda key: self.index[key].get("updated", 0), reverse=True)[:MAX_CACHE_IMAGES]
        stale = [self.index[key] for key in set(self.index) - set(keep)]
        self.index = {key: self.index[key] for key in keep}
        for item in stale:
            digest = item.get("key")
            mime = item.get("mime")
            if digest and mime in ("image/jpeg", "image/png", "image/webp"):
                ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[mime]
                try:
                    await self.manager.hass.async_add_executor_job((self.cache_dir / f"{digest}.{ext}").unlink, True)
                except OSError:
                    pass
