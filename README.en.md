# 🇬🇧 AURA Player — Media Player Cloud for Home Assistant

[← Main page](README.md) · [Tiếng Việt](README.vi.md) · [Copyright & legal](docs/LEGAL.en.md)

![AURA Player](docs/assets/hero.jpg)

**Release:** v0.10.0 (beta) · **Home Assistant:** 2026.11+ (per `hacs.json`; not validated on every patch release) · **Type:** Custom integration with Lovelace card · **Unofficial community project.**

Organize and play music across cloud links, NAS shares and Home Assistant Media folders. No copyrighted music, provider credentials or streaming accounts are bundled. All screenshots are demonstrations with sample data.

## 1. Features

- **Music sources:** public Google Drive folder links without an API key (unofficial HTML parsing, subject to breakage); optional Drive API key; OneDrive shared link with Microsoft Graph `Files.Read` token; local HA media folders and mounted SMB/NFS NAS sources.
- **Library:** recursive subfolders as playlists, searchable catalog, favorites, scheduled rescan (5–1440 minutes), persistent metadata cache and stale-catalog retention if scanning fails.
- **Streaming:** 64 KiB chunks and HTTP Range where supported; does not store full music files on HA. Explicit Download action beside each favorite button.
- **Controls:** play/pause/stop/next/previous/seek/volume/mute/shuffle/repeat; select one or several Home Assistant `media_player` speakers (Cast, DLNA, TV) already exposed through their own integrations. Actual features depend on the device.
- **State synchronization:** HA-managed playback session with WebSocket updates across open dashboards. Sample-accurate multiroom playback requires supported native speaker grouping; mixed speakers may drift.
- **Covers:** read embedded MP3/FLAC artwork for HA/NAS, use same-name/folder artwork or query MusicBrainz/Cover Art Archive for high-confidence matches. Blurred backdrop behind a crisp vinyl-disc cover, visible center hole. Small artwork cache; background lookup never delays playback.
- **Visual experience:** six themes, animated vinyl, ten real-FFT visualizers, 5-band EQ, preamp, compressor, stereo balance; card-container-aware responsive layout with independently scrolling long playlists.
- **Home Assistant:** UI config/options flow, native `media_player`, Media Browser, Lovelace card & card editor; auto-register resource in storage mode. YAML dashboard resource requires manual entry.

## 2. Installation

**Option A — Home Assistant Marketplace / HACS**

[![Open Marketplace repository](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=khaisilk1910&repository=media_player_cloud&category=integration)

[![Open HACS repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=khaisilk1910&repository=media_player_cloud&category=integration)

Open the repository and add it as a **custom integration repository** if it is not listed yet; install and restart HA. Buttons do not imply the repository is approved or listed by default.

**Option B — Manual**

Download the source or release from [GitHub](https://github.com/khaisilk1910/media_player_cloud), then copy the **whole** `custom_components/media_player_cloud/` directory to `<HA config>/custom_components/media_player_cloud/`. Keep the `frontend`, `brand` and `translations` folders. Restart Home Assistant.

**Configure after the files are installed:**

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=media_player_cloud)

Or open **Settings → Devices & services → Add integration → Media Player Cloud**. Choose speaker entities and specify an HA URL reachable by your speakers, e.g. `http://192.168.1.20:8123`. Do not use `localhost` for remote speakers.

**Add the dashboard card:** Dashboard → Edit → Add card → **AURA Player · Media Player Cloud**. For YAML Lovelace resources:

```yaml
lovelace:
  resource_mode: yaml
  resources:
    - url: /media_player_cloud_static/aura-player-card.js?v=0.10.0
      type: module
```

Optional card YAML:

```yaml
type: custom:aura-player-card
title: AURA Player
theme: sapphire # gold, sapphire, aurora, amethyst, rose, pearl
show_visualizer: true
```

## 3. Sources and playlists

| Source | Inputs | Requirements |
|---|---|---|
| Public Google Drive | Folder name, `drive.google.com/drive/folders/...` URL | `Anyone with the link – Viewer`; unofficial parser may fail due to Google changes |
| Google Drive API | Folder URL, optional API key | API key alone does not grant access to private folders |
| OneDrive | Shared link and Microsoft Graph access token | Tokens expire; automatic OAuth refresh is not yet available |
| HA Media | Local directory e.g. `/media/music` | Must be a path exposed via HA media directories |
| Mounted NAS | Directory e.g. `/media/NAS_Music` | First mount SMB/NFS via HA OS Storage or on the container host; no direct `smb://` input |

From the card choose **Sources → Add**, enter source type, name, URL/path and scan interval. Scan now to refresh. Subdirectories become playlists. Metadata and modest artwork cache may be stored under `.storage`; whole audio tracks are not cached on HA.

### NAS setup

- **HA OS:** Settings → System → Storage → Add storage → SMB/CIFS or NFS → `Usage: Media` → e.g. `NAS_Music`, then use `/media/NAS_Music` in AURA.
- **HA Container:** mount host storage into the HA container, e.g. `/srv/music:/media/music:ro`; enter the **container** path.
- **Custom media_dirs:** configure and restart Home Assistant:

```yaml
homeassistant:
  media_dirs:
    local: /media
    music: /config/music
```

## 4. Speakers and realtime FFT

Select checked Home Assistant `media_player` output entities in the speaker picker. Multiple selected speakers receive volume (0–1 at the HA service level), play, pause and stop commands. Native `media_player.join` grouping is attempted only when supported. Independent Cast/DLNA devices are not sample synchronized.

When listening locally, FFT is computed from the browser PCM audio graph. For remote speakers, the dashboard may fetch an extra **muted** copy of the stream to analyze. This does not measure sound emitted by the speaker and may be delayed or unavailable due to autoplay, CORS, codec and bandwidth constraints. Audio DSP sliders apply to browser playback, **not automatically to external speakers**.

## 5. Artwork and cache

When you select a song, artwork priority is: **ID3/FLAC embedded → matching file cover → album/folder cover → high-confidence MusicBrainz / Cover Art Archive match**. One photo is rendered twice: blurred/dimmed under the track info area, sharp within the spinning vinyl face (with spindle hole). Lookup runs asynchronously without blocking playback. Third-party album artwork may be copyrighted and cannot be redistributed freely.

## 6. Six themes and responsive behavior

![Themes](docs/assets/themes.png)

`gold` (Obsidian Gold), `sapphire` (Sapphire Night), `aurora` (Arctic Aurora), `amethyst` (Amethyst Velvet), `rose` (Rose Noir), `pearl` (Pearl Studio). The theme picker saves a local browser preference and does not restart audio. A `ResizeObserver` adapts to the actual Lovelace card width (down to roughly 280px) with long-list scrolling independent of card height.

![Narrow player](docs/assets/responsive-small.png)

## 7. Updating and troubleshooting

- Back up HA before upgrades. Replace the **entire** custom integration directory, restart HA, then hard-refresh the dashboard. For YAML resources use `?v=0.10.0`.
- Keep `.storage/media_player_cloud.*` when updating to preserve the cached library. Remove the integration through Settings → Devices & services to uninstall it.
- **Missing card:** check Lovelace resource, refresh browser cache, inspect browser console errors.
- **Silent Cast/DLNA output:** check that the speaker can reach the HA stream URL; test a standard MP3; inspect device supported features and source codecs.
- **Drive scan error:** verify public permission; provider may change HTML/download restrictions.
- **OneDrive 401:** obtain a fresh Graph token.
- **Artwork absent or wrong:** provide accurate tags, or use `folder.jpg`/`Song.jpg`; artwork matching is deliberately conservative.
- **Logs:** Settings → System → Logs. Never publish active stream URLs, tokens, passwords or keys in issues. [Open an issue](https://github.com/khaisilk1910/media_player_cloud/issues) with HA release, speaker model, redacted logs and reproducible steps.

## 8. Copyright, personal use and warranty disclaimer

- Beta integration; **not confirmed to work on every real HA/NAS/Cast/DLNA/TV setup**. Providers may alter APIs, permission systems or rate limits.
- Only play and download music you are authorized to use. A publicly accessible link **does not** grant copying or redistribution permission. "Personal use" is **not** a universal exception to copyright law. Never circumvent DRM or service restrictions.
- You are responsible for source access, content permissions, data usage charges, credentials, jurisdictional laws and the terms of Google, Microsoft, MusicBrainz and Cover Art Archive. The project neither supplies nor licenses copyrighted music.
- **Not affiliated with or endorsed by** Home Assistant, Google or Microsoft. Code is provided **“AS IS”** without warranties as described in the [MIT License](LICENSE). [Read full notice](docs/LEGAL.en.md).

[GitHub](https://github.com/khaisilk1910/media_player_cloud) · [Report a bug](https://github.com/khaisilk1910/media_player_cloud/issues) · [Changelog](CHANGELOG.md)


## Instant fallback artwork and playback priority (v0.10.0)

- Audio playback starts **without waiting for artwork lookup** across Google Drive, OneDrive, NAS or Home Assistant folders.
- Six bundled lightweight WebP covers are always available offline, consistently selected per track ID without adding cloud calls at HA startup.
- Cover priority: source sidecar/folder image or embedded MP3/FLAC artwork, followed by a verified MusicBrainz + Cover Art Archive match **only when credible song and artist metadata are available**.
- Unknown artists and ambiguous matches retain the default, rather than guessing unrelated album art.
- The verified image must load and decode before replacing the default; failed or stale cover requests cannot replace the current track's art.
- The cover image stays sharp on the vinyl with a visible spindle hole; a blurred version appears behind the song information. Library thumbnails show fallbacks too.

![Six bundled default artwork designs](docs/assets/default-covers-gallery.webp)
