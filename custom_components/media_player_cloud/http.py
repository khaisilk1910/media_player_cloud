"""Signed, byte-streaming cloud relay for LAN speakers and browser playback."""
from __future__ import annotations

import asyncio
import logging
import os
import re
from contextlib import asynccontextmanager
from html.parser import HTMLParser
from urllib.parse import quote, urljoin, urlparse, urlencode, parse_qs

from aiohttp import web, ClientError, ClientTimeout
from homeassistant.components.http import HomeAssistantView

from .const import DOMAIN
from .local_sources import LOCAL_KINDS, open_media_file
from .sources import SourceError

_LOGGER = logging.getLogger(__name__)
RANGE_RE = re.compile(r"^bytes=\d*-\d*$")


class _GoogleDownloadHTML(HTMLParser):
    """Discover the download form Google may show for large public files."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.action = ""
        self.fields = {}
        self.confirm_link = ""
        self._inside_download_form = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'form' and ('download' in str(a.get('id', '')).lower() or
                              'download' in str(a.get('action', '')).lower()):
            self._inside_download_form = True
            self.action = a.get('action', '')
            self.fields = {}
        elif tag == 'input' and self._inside_download_form:
            key = a.get('name', '')
            if key in ('id', 'export', 'confirm', 'uuid', 'at'):
                self.fields[key] = a.get('value', '')
        elif tag == 'a':
            href = a.get('href', '')
            if 'export=download' in href or '/download?' in href:
                self.confirm_link = href

    def handle_endtag(self, tag):
        if tag == 'form':
            self._inside_download_form = False


def _trusted_google_download_url(url):
    try:
        u = urlparse(url)
        host = (u.hostname or '').lower()
        return (u.scheme == 'https' and u.username is None and u.password is None and
                (host in ('drive.google.com', 'docs.google.com', 'drive.usercontent.google.com')
                 or host.endswith('.googleusercontent.com')))
    except ValueError:
        return False


@asynccontextmanager
async def _google_public_stream(session, file_id, headers):
    """Relay public Google Drive bytes. No file is saved to disk.

    Only a fixed Google endpoint and tightly checked Google redirects are used.
    Google's non-API download pages/confirmation flow are undocumented.
    """
    target = 'https://drive.google.com/uc?' + urlencode({'export': 'download', 'id': file_id})
    seen = set()
    last = None
    try:
        for _ in range(8):
            if target in seen or not _trusted_google_download_url(target):
                raise web.HTTPBadGateway(text='Google Drive: vòng chuyển hướng không hợp lệ.')
            seen.add(target)
            last = await session.get(target, headers=headers,
                                     timeout=ClientTimeout(total=None, sock_connect=20, sock_read=90),
                                     allow_redirects=False)
            if last.status in (301, 302, 303, 307, 308):
                nxt = urljoin(target, last.headers.get('Location', ''))
                if not _trusted_google_download_url(nxt):
                    raise web.HTTPBadGateway(text='Google Drive chuyển hướng ngoài miền tải nhạc được phép.')
                last.release()
                last = None
                target = nxt
                continue
            if last.status == 200 and 'text/html' in last.headers.get('Content-Type', '').lower():
                page = await last.content.read(256 * 1024 + 1)
                last.release()
                last = None
                if len(page) > 256 * 1024:
                    raise web.HTTPBadGateway(text='Google Drive: trang xác nhận tải file quá lớn.')
                form = _GoogleDownloadHTML()
                form.feed(page.decode('utf-8', errors='replace'))
                if form.action:
                    nxt = urljoin(target, form.action)
                    args = {key: val for key, val in form.fields.items() if val}
                    if 'id' not in args and urlparse(nxt).path.endswith('/download'):
                        args['id'] = file_id
                    if 'export' not in args and urlparse(nxt).path.endswith('/download'):
                        args['export'] = 'download'
                    sep = '&' if urlparse(nxt).query else '?'
                    target = nxt + (sep + urlencode(args) if args else '')
                elif form.confirm_link:
                    target = urljoin(target, form.confirm_link)
                else:
                    raise web.HTTPBadGateway(text='Google Drive trả về HTML thay vì dữ liệu âm thanh: kiểm tra quyền chia sẻ, giới hạn tải hoặc xác nhận từ Google.')
                if not _trusted_google_download_url(target):
                    raise web.HTTPBadGateway(text='Google Drive: địa chỉ xác nhận tải file không hợp lệ.')
                continue
            yield last
            return
        raise web.HTTPBadGateway(text='Google Drive chuyển hướng quá nhiều lần khi tải file.')
    finally:
        if last is not None:
            last.release()


def _download_disposition(track):
    """RFC 5987 safe filename, with ASCII fallback for older media clients."""
    import re
    name = str(track.get("name") or track.get("title") or "track")
    name = name.replace("/", "_").replace("\\", "_").replace("\r", "_").replace("\n", "_")
    name = "".join(ch for ch in name if ord(ch) >= 32 and ord(ch) != 127)[:180] or "track"
    fallback = re.sub(r"[^A-Za-z0-9._-]", "_", name)[:120] or "track"
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(name, safe='')}"


class CloudStreamView(HomeAssistantView):
    url = "/api/media_player_cloud/{kind}/{entry_id}/{track_id}"
    name = "api:media_player_cloud:stream"
    requires_auth = False  # Cast/DLNA cannot attach HA auth. HMAC expiry is mandatory.

    async def _serve_local(self, request, manager, source, track, kind, file_id, head):
        """Read only a requested slice of mounted/local media via executor.

        os.open uses O_NOFOLLOW for every relative component. No file contents
        are cached or uploaded; Range and HEAD work with Cast and DLNA.
        """
        try:
            fd = await manager.hass.async_add_executor_job(
                open_media_file, source, file_id, manager.media_roots, kind == "cover")
        except SourceError as exc:
            _LOGGER.warning("Local media open failed source=%s code=%s", source["id"][:8], exc.code)
            if exc.code in ("FILE_NOT_FOUND", "SOURCE_NOT_FOUND"):
                raise web.HTTPNotFound(text=str(exc)) from exc
            if exc.code in ("INVALID_LOCAL_FILE", "LOCAL_PATH_FORBIDDEN"):
                raise web.HTTPForbidden(text=str(exc)) from exc
            raise web.HTTPBadGateway(text=str(exc)) from exc
        try:
            meta = await manager.hass.async_add_executor_job(os.fstat, fd)
            size = meta.st_size
            start, end = 0, size - 1
            status = 200
            raw = request.headers.get("Range") if kind != "cover" else None
            if raw:
                if not RANGE_RE.fullmatch(raw.strip()) or len(raw) > 80:
                    raise web.HTTPBadRequest(text="Invalid byte range")
                span = raw.strip()[6:]
                lhs, rhs = span.split("-", 1)
                if size == 0:
                    raise web.HTTPRequestRangeNotSatisfiable(headers={"Content-Range": "bytes */0"})
                if lhs:
                    start = int(lhs)
                    end = min(int(rhs), size - 1) if rhs else size - 1
                else:
                    count = int(rhs) if rhs else 0
                    if count <= 0:
                        raise web.HTTPRequestRangeNotSatisfiable(headers={"Content-Range": f"bytes */{size}"})
                    start = max(0, size - count)
                if start >= size or start > end:
                    raise web.HTTPRequestRangeNotSatisfiable(headers={"Content-Range": f"bytes */{size}"})
                status = 206
            length = max(0, end - start + 1)
            content_type = track.get("cover_mime", "image/jpeg") if kind == "cover" else track.get("mime", "audio/mpeg")
            response_headers = {"Content-Type": content_type, "Accept-Ranges": "bytes",
                                "Content-Length": str(length), "Cache-Control": "private, no-store",
                                "X-Content-Type-Options": "nosniff"}
            if kind == "download":
                response_headers["Content-Disposition"] = _download_disposition(track)
            if status == 206:
                response_headers["Content-Range"] = f"bytes {start}-{end}/{size}"
            if head:
                return web.Response(status=status, headers=response_headers)
            response = web.StreamResponse(status=status, headers=response_headers)
            await response.prepare(request)
            pos = start
            try:
                while pos <= end:
                    chunk_size = min(64 * 1024, end - pos + 1)
                    data = await manager.hass.async_add_executor_job(os.pread, fd, chunk_size, pos)
                    if not data:
                        break
                    await response.write(data)
                    pos += len(data)
                await response.write_eof()
            except (ConnectionResetError, asyncio.CancelledError):
                _LOGGER.debug("Local media client disconnected source=%s", source["id"][:8])
            except OSError as exc:
                _LOGGER.warning("Local media streaming error source=%s type=%s", source["id"][:8], type(exc).__name__)
                # Response may have already started: do not try sending another status.
                response.force_close()
            return response
        finally:
            await manager.hass.async_add_executor_job(os.close, fd)

    async def get(self, request, kind, entry_id, track_id):
        return await self._serve(request, kind, entry_id, track_id, head=False)

    async def head(self, request, kind, entry_id, track_id):
        return await self._serve(request, kind, entry_id, track_id, head=True)

    async def _serve(self, request, kind, entry_id, track_id, head=False):
        if kind not in ("stream", "cover", "download", "artwork"):
            raise web.HTTPNotFound()
        manager = request.app["hass"].data.get(DOMAIN, {}).get(entry_id)
        if not manager or not manager.validate_signature(track_id, kind, request.query.get("exp"), request.query.get("sig", "")):
            raise web.HTTPForbidden(text="Invalid or expired media link")
        track = manager.tracks.get(track_id)
        if not track:
            raise web.HTTPNotFound()
        if kind == "artwork":
            image = manager.artwork.image_file(track)
            if not image:
                raise web.HTTPNotFound(text="Artwork is not cached")
            path, mime = image  # Digested paths only; never user-supplied paths.
            try:
                data = await manager.hass.async_add_executor_job(path.read_bytes)
            except (FileNotFoundError, PermissionError):
                raise web.HTTPNotFound(text="Artwork was removed from cache") from None
            if len(data) > 1_500_000:
                raise web.HTTPBadGateway(text="Invalid artwork size")
            response_headers = {"Content-Type": mime, "Content-Length": str(len(data)),
                                "Cache-Control": "private, max-age=600", "X-Content-Type-Options": "nosniff"}
            return web.Response(status=200, headers=response_headers, body=b"" if head else data)
        source = manager.sources.get(track["source_id"])
        if not source:
            raise web.HTTPNotFound()
        file_id = track.get("cover_id") if kind == "cover" else track.get("file_id")
        if not file_id:
            raise web.HTTPNotFound()
        if source.get("kind") in LOCAL_KINDS:
            return await self._serve_local(request, manager, source, track, kind, file_id, head)
        headers = {"Accept": "*/*"}
        if kind != "cover" and "Range" in request.headers:
            raw = request.headers["Range"].strip()
            if not RANGE_RE.fullmatch(raw) or len(raw) > 80:
                raise web.HTTPBadRequest(text="Invalid byte range")
            headers["Range"] = raw
        if head:
            h = {"Content-Type": track.get("cover_mime", "image/jpeg") if kind == "cover" else track.get("mime", "audio/mpeg"),
                 "Accept-Ranges": "bytes", "Cache-Control": "private, max-age=0"}
            if kind != "cover" and track.get("size"):
                h["Content-Length"] = str(track["size"])
            if kind == "download":
                h["Content-Disposition"] = _download_disposition(track)
            return web.Response(status=200, headers=h, body=b"")
        public_google = source["kind"] == "google_drive" and not source.get("api_key")
        if source["kind"] == "google_drive":
            if not public_google:
                url = f"https://www.googleapis.com/drive/v3/files/{quote(file_id, safe='')}"
                params = {"alt": "media", "key": source["api_key"]}
                resource_key = (track.get("cover_resource_key") if kind == "cover" else track.get("resource_key")) or ""
                if resource_key:
                    headers["X-Goog-Drive-Resource-Keys"] = f"{file_id}/{resource_key}"
        elif source["kind"] == "onedrive":
            drive_id = (track.get("cover_drive_id") if kind == "cover" else track.get("drive_id")) or ""
            url = f"https://graph.microsoft.com/v1.0/drives/{quote(drive_id, safe='')}/items/{quote(file_id, safe='')}/content"
            params = None
            headers["Authorization"] = f"Bearer {source['access_token']}"
        else:
            raise web.HTTPNotFound()
        # Data is relayed 64KB at a time. Never write songs to HA storage.
        try:
            stream = (_google_public_stream(manager.session, file_id, headers) if public_google else
                      manager.session.get(url, params=params, headers=headers,
                                          timeout=ClientTimeout(total=None, sock_connect=20, sock_read=90),
                                          allow_redirects=True, max_redirects=5))
            async with stream as upstream:
                if upstream.status in (401, 403):
                    _LOGGER.warning("Cloud stream access denied: source=%s status=%d", track["source_id"][:8], upstream.status)
                    raise web.HTTPBadGateway(text="Cloud access denied: check permissions / token")
                if upstream.status in (404, 410):
                    raise web.HTTPNotFound(text="Cloud file no longer exists")
                if upstream.status == 416:
                    raise web.HTTPRequestRangeNotSatisfiable()
                if upstream.status not in (200, 206):
                    _LOGGER.warning("Cloud media upstream HTTP %s", upstream.status)
                    raise web.HTTPBadGateway(text=f"Cloud provider returned HTTP {upstream.status}")
                content_type = upstream.headers.get("Content-Type", "")
                if 'text/html' in content_type.lower():
                    raise web.HTTPBadGateway(text='Cloud trả về trang HTML thay vì file âm thanh; hãy kiểm tra quyền chia sẻ hoặc giới hạn tải.')
                if not content_type or content_type.startswith("application/octet-stream"):
                    content_type = track.get("cover_mime", "image/jpeg") if kind == "cover" else track.get("mime", "audio/mpeg")
                passthrough = {"Content-Type": content_type,
                               "Cache-Control": "private, no-store", "Accept-Ranges": "bytes"}
                for key in ("Content-Length", "Content-Range", "ETag", "Last-Modified"):
                    if key in upstream.headers:
                        passthrough[key] = upstream.headers[key]
                if "Content-Length" not in passthrough and upstream.status == 200 and kind == "stream" and track.get("size"):
                    passthrough["Content-Length"] = str(track["size"])
                if kind == "download":
                    passthrough["Content-Disposition"] = _download_disposition(track)
                response = web.StreamResponse(status=upstream.status, headers=passthrough)
                await response.prepare(request)
                try:
                    async for chunk in upstream.content.iter_chunked(64 * 1024):
                        await response.write(chunk)
                    await response.write_eof()
                except (ConnectionResetError, asyncio.CancelledError):
                    _LOGGER.debug("Audio client disconnected while streaming %s", track_id)
                return response
        except (ClientError, TimeoutError, asyncio.TimeoutError) as exc:
            _LOGGER.warning("Cloud streaming network error %s: %s", track_id, type(exc).__name__)
            raise web.HTTPBadGateway(text="Cloud streaming network timeout") from exc
