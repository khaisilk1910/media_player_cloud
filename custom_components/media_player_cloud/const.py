"""Shared constants for Media Player Cloud."""
from datetime import timedelta

DOMAIN = "media_player_cloud"
VERSION = "0.11.0"
PLATFORMS = ["media_player"]
DEFAULT_SCAN_MINUTES = 30
MIN_SCAN_MINUTES = 5
MAX_SCAN_MINUTES = 1440
DEFAULT_NAME = "Media Player Cloud"
URL_BASE = "/media_player_cloud_static"
HTTP_BASE = "/api/media_player_cloud"
SOURCE_KINDS = ("google_drive", "onedrive", "local", "nas")
SUPPORTED_AUDIO = (".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus", ".wma")
COVER_NAMES = ("cover.jpg", "folder.jpg", "front.jpg", "cover.png", "folder.png", "front.png", "album.jpg")
SYNC_TICK = timedelta(minutes=1)
MAX_FILES = 10000
MAX_FOLDERS = 1000
