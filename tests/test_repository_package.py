"""Lightweight checks for branding assets and repository publishing metadata."""
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT / "custom_components" / "media_player_cloud"


def png_dims(path):
    with path.open("rb") as f:
        header = f.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", header[16:24])


def test_brand_png_sizes():
    expected = {
        "icon.png": (256, 256),
        "icon@2x.png": (512, 512),
        "dark_icon.png": (256, 256),
        "dark_icon@2x.png": (512, 512),
        "logo.png": (710, 200),
        "logo@2x.png": (1420, 400),
        "dark_logo.png": (710, 200),
        "dark_logo@2x.png": (1420, 400),
    }
    for name, dims in expected.items():
        assert png_dims(INTEGRATION / "brand" / name) == dims


def test_manifest_and_version_match():
    manifest = json.loads((INTEGRATION / "manifest.json").read_text())
    hacs = json.loads((ROOT / "hacs.json").read_text())
    assert manifest["domain"] == "media_player_cloud"
    assert manifest["version"] == "0.10.0"
    assert manifest["config_flow"] is True
    assert manifest["codeowners"] == ["@khaisilk1910"]
    assert manifest["documentation"] == "https://github.com/khaisilk1910/media_player_cloud"
    assert manifest["issue_tracker"].endswith("/media_player_cloud/issues")
    assert "homeassistant" in hacs
    assert 'VERSION = "0.10.0"' in (INTEGRATION / "const.py").read_text()
    assert 'AURA_VERSION = "0.10.0"' in (INTEGRATION / "frontend" / "aura-player-card.js").read_text()


def test_readme_and_images_present():
    for p in ("README.md", "README.vi.md", "README.en.md", "docs/LEGAL.vi.md", "docs/LEGAL.en.md", "docs/BRANDING.md", "docs/PUBLISHING.md", "LICENSE"):
        assert (ROOT / p).is_file()
    for p in ("hero.jpg", "player.png", "player-mobile.png", "themes.png", "sources.png", "multiroom.png"):
        assert (ROOT / "docs" / "assets" / p).is_file()
    for readme in ("README.md", "README.vi.md", "README.en.md"):
        txt = (ROOT / readme).read_text()
        assert "marketplace_repository" in txt
        assert "config_flow_start" in txt
        assert "khaisilk1910" in txt
        assert "media_player_cloud" in txt


def test_bundled_default_cover_assets():
    from PIL import Image
    covers = INTEGRATION / "frontend" / "covers"
    files = list(covers.glob("*.webp"))
    assert len(files) == 6
    for file in files:
        with Image.open(file) as image:
            assert image.size == (440, 440)
            image.verify()
        assert file.stat().st_size < 80_000
    assert (ROOT / "docs/assets/default-covers-gallery.webp").is_file()


def test_mit_and_personal_use_distinct():
    lic = (ROOT / "LICENSE").read_text()
    assert "MIT License" in lic
    assert "Permission is hereby granted" in lic
    for lang in ("vi", "en"):
        txt = (ROOT / "docs" / f"LEGAL.{lang}.md").read_text()
        assert "MIT" in txt
        assert "DRM" in txt


def test_no_old_repo_placeholder_in_runtime():
    for p in INTEGRATION.rglob("*"):
        if p.suffix not in (".py", ".json", ".js", ".yaml"):
            continue
        content = p.read_text()
        assert "github.com/OWNER" not in content, p
        assert "media-player-cloud/issues" not in content, p
