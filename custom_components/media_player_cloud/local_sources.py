"""Read-only local/NAS media sources under Home Assistant approved media roots.

NAS directories must already be mounted by Home Assistant OS or its container
host. AURA does not mount shares, store SMB credentials, or read files at startup.
All potentially blocking filesystem operations are run in an executor.
"""
from __future__ import annotations

from hashlib import sha256
import logging
import mimetypes
import os
from pathlib import Path, PurePosixPath
import stat

from .const import COVER_NAMES, MAX_FILES, MAX_FOLDERS, SUPPORTED_AUDIO
from .sources import SourceError, choose_source_cover

_LOGGER = logging.getLogger(__name__)
LOCAL_KINDS = ("local", "nas")
COVER_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")


def configured_media_roots(hass) -> list[dict[str, str]]:
    """Return only Home Assistant media_dirs + the standard /media location.

    Never expose /config, /ssl, /share or arbitrary external paths by default.
    For other paths, the user must configure homeassistant.media_dirs first.
    """
    config = getattr(hass, "config", None)
    mapping = getattr(config, "media_dirs", None) or {}
    roots = []
    if isinstance(mapping, dict):
        for label, path in mapping.items():
            if isinstance(path, (str, os.PathLike)) and os.path.isabs(str(path)):
                roots.append({"label": str(label), "path": os.path.normpath(str(path))})
    if "/media" not in {r["path"] for r in roots}:
        roots.append({"label": "Home Assistant /media (gồm NAS đã mount)", "path": "/media"})
    return roots


def _allowed_paths(allowed_roots):
    return [Path(item["path"] if isinstance(item, dict) else item).resolve(strict=False)
            for item in allowed_roots]


def _is_relative_to(path: Path, root: Path):
    return path == root or root in path.parents


def validate_local_source(path: str, allowed_roots) -> dict:
    """Ensure local media root is inside an HA-approved media folder."""
    if not isinstance(path, str) or not path.strip() or "\x00" in path:
        raise SourceError("INVALID_LOCAL_PATH", "Hãy nhập đường dẫn thư mục nhạc trong /media hoặc media_dirs.")
    path = path.strip()
    if path.startswith(("smb://", "nfs://", "\\\\")):
        raise SourceError("NAS_NOT_MOUNTED", "Cần mount NAS trong Settings → System → Storage (Media) trước khi chọn thư mục.")
    if not os.path.isabs(path):
        raise SourceError("INVALID_LOCAL_PATH", "Đường dẫn phải tuyệt đối, ví dụ /media/nhac hoặc /media/NAS_Music.")
    try:
        resolved = Path(path).resolve(strict=False)
        allowed = _allowed_paths(allowed_roots)
    except (OSError, RuntimeError, ValueError) as exc:
        raise SourceError("INVALID_LOCAL_PATH", "Đường dẫn thư mục không hợp lệ.") from exc
    if not any(_is_relative_to(resolved, root) for root in allowed):
        raise SourceError("LOCAL_PATH_FORBIDDEN", "Thư mục không nằm trong /media hoặc media_dirs đã khai báo ở Home Assistant.")
    return {"local_path": str(resolved)}


def _require_directory(path: str, allowed_roots):
    validated = validate_local_source(path, allowed_roots)
    root = Path(validated["local_path"])
    try:
        if not root.exists():
            raise SourceError("SOURCE_NOT_FOUND", "Không tìm thấy thư mục. Nếu là NAS, hãy kiểm tra kết nối Storage/mount.")
        if not root.is_dir():
            raise SourceError("NOT_DIRECTORY", "Đường dẫn không phải thư mục nhạc.")
        # Both scandir and opening a directory can fail when a NAS mount drops.
        with os.scandir(root) as directory:
            next(directory, None)
    except PermissionError as exc:
        raise SourceError("LOCAL_ACCESS_DENIED", "Home Assistant không có quyền đọc thư mục. Kiểm tra quyền NAS/mount.") from exc
    except (OSError, TimeoutError) as exc:
        raise SourceError("LOCAL_IO_ERROR", f"Lỗi đọc thư mục/NAS ({type(exc).__name__}).") from exc
    return root


def scan_local_source(source: dict, allowed_roots) -> list[dict]:
    """Scan metadata only, no audio loading, no symlink traversal or writes."""
    root = _require_directory(source["url"], allowed_roots)
    tracks = []
    stack = [(root, "")]
    folders_seen = 0
    while stack:
        folder_path, folder_rel = stack.pop()
        folders_seen += 1
        if folders_seen > MAX_FOLDERS:
            raise SourceError("SOURCE_TOO_LARGE", "Nguồn có quá nhiều thư mục (tối đa 1000).")
        try:
            with os.scandir(folder_path) as it:
                entries = list(it)
            entries.sort(key=lambda e: e.name.casefold())
            dirs = [e for e in entries if e.is_dir(follow_symlinks=False)]
            files = [e for e in entries if e.is_file(follow_symlinks=False)]
        except PermissionError as exc:
            raise SourceError("LOCAL_ACCESS_DENIED", f"Không có quyền đọc thư mục playlist: {folder_rel or '/'}.") from exc
        except (OSError, TimeoutError) as exc:
            raise SourceError("LOCAL_IO_ERROR", f"Không truy cập được thư mục/NAS: {folder_rel or '/'} ({type(exc).__name__}).") from exc
        if len(tracks) + len(files) > MAX_FILES + MAX_FOLDERS:
            raise SourceError("SOURCE_TOO_LARGE", "Nguồn nhạc vượt giới hạn tối đa 10000 file.")
        cover_by_name = {e.name.casefold(): e for e in files
                         if e.name.casefold().endswith(COVER_EXTENSIONS)}
        cover_mtimes = {}
        for item in files:
            if not item.name.casefold().endswith(SUPPORTED_AUDIO):
                continue
            rel = f"{folder_rel}/{item.name}" if folder_rel else item.name
            try:
                file_stat = item.stat(follow_symlinks=False)
            except FileNotFoundError:  # A file can be removed during a NAS scan.
                raise SourceError("LOCAL_IO_ERROR", f"Tệp vừa bị thay đổi trong lúc quét: {rel}.") from None
            except PermissionError as exc:
                raise SourceError("LOCAL_ACCESS_DENIED", f"Không có quyền đọc metadata: {rel}.") from exc
            except OSError as exc:
                raise SourceError("LOCAL_IO_ERROR", f"Lỗi đọc file NAS: {rel} ({type(exc).__name__}).") from exc
            if not stat.S_ISREG(file_stat.st_mode):
                continue
            stem = item.name.rsplit(".", 1)[0]
            chunks = stem.split(" - ", 1)
            artist, title = (chunks[0], chunks[1]) if len(chunks) == 2 else ("Không rõ nghệ sĩ", stem)
            track_id = f"{source['id']}:local:{sha256(rel.encode('utf-8')).hexdigest()[:32]}"
            cover = choose_source_cover(cover_by_name, item.name)
            if cover and cover.name not in cover_mtimes:
                try:
                    cover_mtimes[cover.name] = str(cover.stat(follow_symlinks=False).st_mtime_ns)
                except OSError:
                    cover_mtimes[cover.name] = ""
            cover_rel = (f"{folder_rel}/{cover.name}" if folder_rel else cover.name) if cover else ""
            tracks.append({
                "id": track_id, "source_id": source["id"], "file_id": rel,
                "drive_id": "", "folder": folder_rel, "name": item.name,
                "title": title, "artist": artist, "size": file_stat.st_size,
                "modified": str(file_stat.st_mtime_ns),
                "mime": mimetypes.guess_type(item.name)[0] or "audio/mpeg",
                "resource_key": "", "cover_id": cover_rel,
                "cover_drive_id": "", "cover_mime": (mimetypes.guess_type(cover.name)[0] or "image/jpeg") if cover else "image/jpeg",
                "cover_modified": cover_mtimes.get(cover.name, "") if cover else "",
                "favorite": False,
            })
            if len(tracks) > MAX_FILES:
                raise SourceError("SOURCE_TOO_LARGE", "Nguồn nhạc có quá 10000 bài.")
        for folder in reversed(dirs):
            sub = f"{folder_rel}/{folder.name}" if folder_rel else folder.name
            stack.append((Path(folder.path), sub))
    return tracks


def open_media_file(source: dict, relpath: str, allowed_roots, cover=False):
    """Open a local file without following symlinks at any path component.

    Returns an fd that remains tied to the selected inode even if the NAS changes
    directory entries while the response is streamed. Callers must close it.
    """
    if not isinstance(relpath, str) or len(relpath) > 4096 or "\\" in relpath or "\x00" in relpath:
        raise SourceError("INVALID_LOCAL_FILE", "Đường dẫn file không hợp lệ.")
    parts = PurePosixPath(relpath).parts
    if not parts or any(p in ("", ".", "..") for p in parts) or relpath.startswith("/") or "//" in relpath:
        raise SourceError("INVALID_LOCAL_FILE", "Không chấp nhận đường dẫn file nằm ngoài thư mục nguồn.")
    if cover:
        if not relpath.lower().endswith(COVER_EXTENSIONS):
            raise SourceError("INVALID_LOCAL_FILE", "Định dạng ảnh cover không được hỗ trợ.")
    elif not relpath.lower().endswith(SUPPORTED_AUDIO):
        raise SourceError("INVALID_LOCAL_FILE", "Tệp không phải định dạng nhạc hỗ trợ.")
    root = _require_directory(source["url"], allowed_roots)
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    directory_flags = flags | getattr(os, "O_DIRECTORY", 0)
    fd = None
    try:
        fd = os.open(root, directory_flags)
        for part in parts[:-1]:
            next_fd = os.open(part, directory_flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        media_fd = os.open(parts[-1], flags, dir_fd=fd)
        if not stat.S_ISREG(os.fstat(media_fd).st_mode):
            os.close(media_fd)
            raise SourceError("INVALID_LOCAL_FILE", "Không thể phát một thư mục hoặc file đặc biệt.")
        return media_fd
    except FileNotFoundError as exc:
        raise SourceError("FILE_NOT_FOUND", "File nhạc/cover đã bị xóa hoặc NAS đang ngắt kết nối.") from exc
    except PermissionError as exc:
        raise SourceError("LOCAL_ACCESS_DENIED", "Home Assistant không có quyền đọc file nhạc/cover.") from exc
    except OSError as exc:
        raise SourceError("LOCAL_IO_ERROR", f"Không đọc được file từ NAS/ổ đĩa ({type(exc).__name__}).") from exc
    finally:
        if fd is not None:
            os.close(fd)
