"""Cloud API scanners. No music payload is written to disk."""
from __future__ import annotations

import base64
import logging
import mimetypes
import re
from html.parser import HTMLParser
from urllib.parse import urljoin
from urllib.parse import parse_qs, urlparse

import aiohttp

from .const import COVER_NAMES, MAX_FILES, MAX_FOLDERS, SUPPORTED_AUDIO

_LOGGER = logging.getLogger(__name__)
GOOGLE_FOLDER_RE = re.compile(r"^/drive/(?:u/\d+/)?folders/([\w-]{10,})")
FILE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,256}$")


class SourceError(Exception):
    """Sanitized provider error, safe to show on the dashboard."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def validate_source(kind: str, link: str, api_key: str = "", access_token: str = "") -> dict:
    """Parse only known cloud URLs; never accept arbitrary network destinations."""
    parsed = urlparse(link.strip())
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise SourceError("INVALID_URL", "Link phải là URL HTTPS hợp lệ.")
    host = parsed.hostname.lower()
    if kind == "google_drive":
        if host not in ("drive.google.com", "www.drive.google.com"):
            raise SourceError("INVALID_HOST", "Nguồn Google Drive cần link drive.google.com/drive/folders/...")
        match = GOOGLE_FOLDER_RE.match(parsed.path)
        if not match:
            raise SourceError("INVALID_FOLDER", "Cần dùng link thư mục Google Drive, không phải link tệp.")
        return {"folder_id": match.group(1), "resource_key": parse_qs(parsed.query).get("resourcekey", [""])[0]}
    if kind == "onedrive":
        if not (host in ("1drv.ms", "onedrive.live.com") or host.endswith(".sharepoint.com")):
            raise SourceError("INVALID_HOST", "Link OneDrive phải thuộc 1drv.ms, onedrive.live.com hoặc SharePoint.")
        if not access_token.strip():
            raise SourceError("GRAPH_TOKEN_REQUIRED", "OneDrive cần Microsoft Graph access token (Files.Read). Token có thời hạn.")
        return {"share_id": "u!" + base64.urlsafe_b64encode(link.strip().encode()).decode().rstrip("=")}
    raise SourceError("UNSUPPORTED_PROVIDER", f"Không hỗ trợ loại nguồn: {kind}")


def is_audio(name: str, mime: str = "") -> bool:
    return name.lower().endswith(SUPPORTED_AUDIO) or mime.lower().startswith("audio/")


def choose_source_cover(covers: dict, name: str):
    """Prefer song.jpg / song.png before album's folder.jpg."""
    stem = name.rsplit(".", 1)[0].casefold()
    for extension in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = covers.get(stem + extension)
        if candidate:
            return candidate
    return next((covers[base] for base in COVER_NAMES if base in covers), None)


def normalize_track(item: dict, source: dict, folder: str, provider: str, drive_id: str = "") -> dict:
    name = item.get("name") or "Bài hát không tên"
    stem = name.rsplit(".", 1)[0] if "." in name else name
    pieces = stem.split(" - ", 1)
    artist, title = (pieces[0], pieces[1]) if len(pieces) == 2 else ("Không rõ nghệ sĩ", stem)
    tid = f"{source['id']}:{item['id']}"
    return {
        "id": tid, "source_id": source["id"], "file_id": item["id"],
        "drive_id": drive_id, "folder": folder, "name": name, "title": title,
        "artist": artist, "size": int(item.get("size") or 0),
        "modified": item.get("modifiedTime") or item.get("lastModifiedDateTime") or "",
        "mime": ((item.get("mimeType") or (item.get("file") or {}).get("mimeType")) if str(item.get("mimeType") or (item.get("file") or {}).get("mimeType") or "").startswith("audio/") else (mimetypes.guess_type(name)[0] or "audio/mpeg")),
        "resource_key": item.get("resourceKey") or "",
        "cover_id": "", "cover_drive_id": "", "cover_mime": "image/jpeg", "cover_modified": "", "favorite": False,
    }


async def _json(session: aiohttp.ClientSession, url: str, *, headers=None, params=None, provider="Cloud") -> dict:
    """GET trusted provider metadata; don't log URLs containing credentials."""
    try:
        async with session.get(url, headers=headers, params=params, timeout=aiohttp.ClientTimeout(total=30), allow_redirects=False) as resp:
            if resp.status in (401, 403):
                raise SourceError("AUTH_DENIED", f"{provider}: từ chối truy cập (HTTP {resp.status}). Kiểm tra quyền chia sẻ/API key/token.")
            if resp.status in (404, 410):
                raise SourceError("SOURCE_NOT_FOUND", f"{provider}: thư mục/tệp không tồn tại hoặc đã bị xóa (HTTP {resp.status}).")
            if resp.status == 429:
                raise SourceError("RATE_LIMIT", f"{provider}: giới hạn API (429). Hãy tăng chu kỳ quét.")
            if resp.status >= 400:
                _LOGGER.warning("%s metadata HTTP %s", provider, resp.status)
                raise SourceError("PROVIDER_HTTP", f"{provider}: HTTP {resp.status} khi đọc danh sách.")
            if resp.status in (301, 302, 307, 308):
                raise SourceError("API_REDIRECT", f"{provider}: API metadata chuyển hướng không hợp lệ.")
            try:
                body = await resp.json(content_type=None)
            except (ValueError, aiohttp.ContentTypeError) as ex:
                raise SourceError("BAD_RESPONSE", f"{provider}: phản hồi không phải JSON hợp lệ.") from ex
            if not isinstance(body, dict):
                raise SourceError("BAD_RESPONSE", f"{provider}: dữ liệu phản hồi không hợp lệ.")
            if "error" in body:
                raise SourceError("PROVIDER_API", f"{provider}: API trả về lỗi, kiểm tra quyền truy cập và token.")
            return body
    except (aiohttp.ClientError, TimeoutError) as ex:
        raise SourceError("NETWORK", f"{provider}: lỗi mạng/timeout ({type(ex).__name__}).") from ex


# Anonymous Google Drive folder listing, based on the public embedded folder
# view also used by gdown. This is an *undocumented* HTML interface; unlike
# the official API it can change without notice. Never treat a failed parse
# as an empty directory, because the manager preserves existing library data
# when SourceError is raised.
class _PublicFolderParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._title_open = False
        self._href = None
        self._anchor_text = []
        self.entries = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "title":
            self._title_open = True
        elif tag == "a":
            self._href = attributes.get("href")
            self._anchor_text = []

    def handle_data(self, data):
        if self._title_open:
            self.title += data
        if self._href is not None:
            self._anchor_text.append(data)

    def handle_endtag(self, tag):
        if tag == "title":
            self._title_open = False
        elif tag == "a" and self._href is not None:
            href = self._href
            self._href = None
            name = "".join(self._anchor_text).strip()
            self._anchor_text = []
            if not name:
                return
            url = urlparse(urljoin("https://drive.google.com", href))
            if url.scheme != "https" or url.hostname not in ("drive.google.com", "docs.google.com"):
                return
            file_match = re.fullmatch(r"/file/d/([\w-]{10,})/(?:view|preview)/?", url.path)
            folder_match = GOOGLE_FOLDER_RE.match(url.path) if url.hostname == "drive.google.com" else None
            if file_match:
                self.entries.append({"id": file_match.group(1), "name": name,
                                     "mimeType": mimetypes.guess_type(name)[0] or "application/octet-stream",
                                     "resourceKey": parse_qs(url.query).get("resourcekey", [""])[0]})
            elif folder_match:
                self.entries.append({"id": folder_match.group(1), "name": name,
                                     "mimeType": "application/vnd.google-apps.folder",
                                     "resourceKey": parse_qs(url.query).get("resourcekey", [""])[0]})


def parse_public_folder_html(html: str) -> tuple[str, list[dict]]:
    parser = _PublicFolderParser()
    parser.feed(html)
    title = parser.title.strip()
    lower = html[:25000].lower()
    # Authentication / access-denied / captcha pages must not erase the cache.
    if not title or (not parser.entries and any(marker in lower for marker in
                        ('accounts.google.com', 'you need access', 'request access',
                         'sign in to continue', 'captcha', 'quota exceeded'))):
        raise SourceError("PUBLIC_FOLDER_UNAVAILABLE", "Google Drive: không đọc được thư mục công khai. Kiểm tra quyền chia sẻ hoặc giới hạn truy cập Google.")
    # A valid empty embedded folder has a title and an identifiable folder view.
    # Generic HTML with no links is NOT safe to interpret as empty music.
    if not parser.entries and 'folder-view' not in lower and 'embeddedfolderview' not in lower:
        raise SourceError("PUBLIC_FOLDER_FORMAT", "Google Drive: trang chia sẻ không có danh sách tệp nhận diện được; giao diện Google có thể đã thay đổi.")
    return title, parser.entries


async def _public_folder_items(session: aiohttp.ClientSession, folder_id: str) -> list[dict]:
    url = "https://drive.google.com/embeddedfolderview"
    try:
        async with session.get(url, params={"id": folder_id},
                               headers={"Accept": "text/html", "User-Agent": "Mozilla/5.0 (compatible; AURA-CloudPlayer/1.0)"},
                               timeout=aiohttp.ClientTimeout(total=30), allow_redirects=False) as response:
            if response.status in (301, 302, 303, 307, 308):
                raise SourceError("PUBLIC_FOLDER_REDIRECT", "Google Drive chuyển hướng sang trang đăng nhập hoặc xác minh. Hãy kiểm tra chia sẻ công khai.")
            if response.status in (403, 401):
                raise SourceError("PUBLIC_FOLDER_PRIVATE", "Google Drive từ chối truy cập: thư mục chưa công khai hoặc bị giới hạn.")
            if response.status in (404, 410):
                raise SourceError("SOURCE_NOT_FOUND", "Google Drive: thư mục đã bị xóa hoặc link không tồn tại.")
            if response.status == 429:
                raise SourceError("RATE_LIMIT", "Google Drive giới hạn truy cập. Hãy quét lại sau.")
            if response.status != 200:
                raise SourceError("PUBLIC_FOLDER_HTTP", f"Google Drive trả về HTTP {response.status} khi đọc thư mục công khai.")
            if 'text/html' not in response.headers.get('Content-Type', '').lower():
                raise SourceError("PUBLIC_FOLDER_FORMAT", "Google Drive không trả về trang thư mục HTML.")
            if response.content_length is not None and response.content_length > 4 * 1024 * 1024:
                raise SourceError("PUBLIC_FOLDER_TOO_LARGE", "Trang danh sách của Google vượt giới hạn 4MB.")
            content = await response.content.read(4 * 1024 * 1024 + 1)
            if len(content) > 4 * 1024 * 1024:
                raise SourceError("PUBLIC_FOLDER_TOO_LARGE", "Trang danh sách của Google vượt giới hạn 4MB.")
            _, entries = parse_public_folder_html(content.decode('utf-8', errors='replace'))
            return entries
    except (aiohttp.ClientError, TimeoutError) as exc:
        raise SourceError("NETWORK", f"Google Drive: lỗi kết nối khi đọc thư mục ({type(exc).__name__}).") from exc


async def scan_google_public(session: aiohttp.ClientSession, source: dict) -> list[dict]:
    """Discover anonymous public tracks via HTML without downloading media."""
    from collections import deque
    queue = deque([(source['folder_id'], '')])
    visited = set()
    files = []
    folders = 0
    while queue:
        folder_id, path = queue.popleft()
        if folder_id in visited:
            continue
        visited.add(folder_id)
        folders += 1
        if folders > MAX_FOLDERS:
            raise SourceError('SOURCE_TOO_LARGE', 'Google Drive: quá nhiều thư mục.')
        children = await _public_folder_items(session, folder_id)
        if len(children) + len(files) > MAX_FILES + MAX_FOLDERS:
            raise SourceError('SOURCE_TOO_LARGE', 'Google Drive: vượt giới hạn số tệp.')
        covers = {item['name'].lower(): item for item in children if item['name'].lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))}
        # Cover selection occurs per track: song-specific sidecar > folder cover.
        for item in children:
            if item['mimeType'] == 'application/vnd.google-apps.folder':
                queue.append((item['id'], '/'.join(filter(None, (path, item['name'])))))
            elif is_audio(item['name'], item['mimeType']):
                track = normalize_track(item, source, path, 'google_drive')
                cover = choose_source_cover(covers, item['name'])
                if cover:
                    track['cover_id'] = cover['id']
                    track['cover_mime'] = cover['mimeType']
                    track['cover_modified'] = cover.get('modifiedTime') or ''
                    track['cover_resource_key'] = cover.get('resourceKey', '')
                files.append(track)
                if len(files) > MAX_FILES:
                    raise SourceError('SOURCE_TOO_LARGE', 'Google Drive: quá 10000 bài nhạc.')
    return files


async def scan_google(session: aiohttp.ClientSession, source: dict) -> list[dict]:
    if not source.get("api_key"):
        return await scan_google_public(session, source)
    folder_id = source["folder_id"]
    api_key = source["api_key"]
    headers = {}
    if source.get("resource_key"):
        headers["X-Goog-Drive-Resource-Keys"] = f"{folder_id}/{source['resource_key']}"
    # Request folder metadata first so deleted/restricted folders do not appear as empty playlists.
    root = await _json(session, f"https://www.googleapis.com/drive/v3/files/{folder_id}",
                       headers=headers, params={"key": api_key, "fields": "id,name,mimeType,trashed"}, provider="Google Drive")
    if root.get("mimeType") != "application/vnd.google-apps.folder" or root.get("trashed"):
        raise SourceError("INVALID_FOLDER", "Google Drive: link không trỏ tới thư mục đang tồn tại.")
    queue = [(folder_id, "")]
    files = []
    folder_count = 0
    while queue:
        parent, rel = queue.pop(0)
        folder_count += 1
        if folder_count > MAX_FOLDERS:
            raise SourceError("SOURCE_TOO_LARGE", "Quá 1000 thư mục; hãy chia nguồn nhỏ hơn.")
        page = None
        media = []
        while True:
            args = {"key": api_key, "q": f"'{parent}' in parents and trashed = false",
                    "fields": "nextPageToken,files(id,name,mimeType,size,modifiedTime,resourceKey)",
                    "pageSize": 1000, "supportsAllDrives": "true", "includeItemsFromAllDrives": "true"}
            if page:
                args["pageToken"] = page
            result = await _json(session, "https://www.googleapis.com/drive/v3/files", headers=headers, params=args, provider="Google Drive")
            media.extend(result.get("files", []))
            if len(media) + len(files) > MAX_FILES + MAX_FOLDERS:
                raise SourceError("SOURCE_TOO_LARGE", "Quá 10000 bài hát trong nguồn.")
            page = result.get("nextPageToken")
            if not page:
                break
        covers = {x.get("name", "").lower(): x for x in media if x.get("mimeType", "").startswith("image/")}
        # Cover selection occurs per track.
        for item in media:
            if item.get("mimeType") == "application/vnd.google-apps.folder":
                queue.append((item["id"], "/".join(filter(None, (rel, item["name"])))) )
            elif is_audio(item.get("name", ""), item.get("mimeType", "")):
                track = normalize_track(item, source, rel, "google_drive")
                cover = choose_source_cover(covers, item["name"])
                if cover:
                    track["cover_id"] = cover["id"]
                    track["cover_mime"] = cover.get("mimeType") or "image/jpeg"
                    track["cover_modified"] = cover.get("modifiedTime") or ""
                    track["cover_resource_key"] = cover.get("resourceKey", "")
                files.append(track)
                if len(files) > MAX_FILES:
                    raise SourceError("SOURCE_TOO_LARGE", "Quá 10000 bài hát trong nguồn.")
    return files


async def scan_onedrive(session: aiohttp.ClientSession, source: dict) -> list[dict]:
    headers = {"Authorization": f"Bearer {source['access_token']}", "Accept": "application/json", "Prefer": "redeemSharingLink"}
    share = source["share_id"]
    root = await _json(session, f"https://graph.microsoft.com/v1.0/shares/{share}/driveItem", headers=headers, provider="OneDrive")
    if root.get("folder") is None:
        raise SourceError("INVALID_FOLDER", "OneDrive: link chia sẻ phải là thư mục, không phải tệp.")
    drive_id = (root.get("parentReference") or {}).get("driveId", "")
    if not drive_id:
        raise SourceError("MISSING_DRIVE", "OneDrive: Graph không trả về driveId. Có thể link thiếu quyền Files.Read.")
    queue = [(root["id"], "", drive_id)]
    files = []
    count = 0
    while queue:
        item_id, folder, drive = queue.pop(0)
        count += 1
        if count > MAX_FOLDERS:
            raise SourceError("SOURCE_TOO_LARGE", "Quá 1000 thư mục OneDrive.")
        url = f"https://graph.microsoft.com/v1.0/drives/{drive}/items/{item_id}/children?$top=200"
        siblings = []
        while url:
            result = await _json(session, url, headers=headers, provider="OneDrive")
            siblings.extend(result.get("value", []))
            if len(siblings) + len(files) > MAX_FILES + MAX_FOLDERS:
                raise SourceError("SOURCE_TOO_LARGE", "Quá 10000 bài hát trong nguồn.")
            url = result.get("@odata.nextLink", "")
            if url and (urlparse(url).scheme != "https" or urlparse(url).hostname != "graph.microsoft.com"):
                raise SourceError("INVALID_PAGINATION", "OneDrive trả về nextLink không đáng tin cậy.")
        covers = {x.get("name", "").lower(): x for x in siblings if "image/" in str((x.get("file") or {}).get("mimeType", ""))}
        # Cover selection occurs per track.
        for item in siblings:
            actual = item.get("remoteItem") or item
            real_drive = (actual.get("parentReference") or {}).get("driveId") or drive
            if actual.get("folder") is not None:
                queue.append((actual["id"], "/".join(filter(None, (folder, item.get("name", "")))), real_drive))
            elif is_audio(item.get("name", ""), (item.get("file") or {}).get("mimeType", "")):
                track = normalize_track(item | {"id": actual["id"]}, source, folder, "onedrive", real_drive)
                cover = choose_source_cover(covers, item["name"])
                if cover:
                    track["cover_id"] = cover["id"]
                    track["cover_mime"] = (cover.get("file") or {}).get("mimeType") or "image/jpeg"
                    track["cover_modified"] = cover.get("lastModifiedDateTime") or ""
                    track["cover_drive_id"] = (cover.get("parentReference") or {}).get("driveId") or drive
                files.append(track)
                if len(files) > MAX_FILES:
                    raise SourceError("SOURCE_TOO_LARGE", "Quá 10000 bài hát trong nguồn.")
    return files


async def scan(session: aiohttp.ClientSession, source: dict) -> list[dict]:
    if source["kind"] == "google_drive":
        return await scan_google(session, source)
    if source["kind"] == "onedrive":
        return await scan_onedrive(session, source)
    raise SourceError("UNSUPPORTED_PROVIDER", "Không nhận diện được loại cloud.")
