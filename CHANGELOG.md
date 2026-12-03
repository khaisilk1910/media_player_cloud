# Changelog

## v0.10.0 — 2026-12-03

- Bundle six small original WebP default music covers; display offline instantly before network artwork resolves.
- Playback and Home Assistant speaker commands do not wait for remote art.
- Show the same default image as a blurred panel backdrop and sharp vinyl artwork; keep the spindle hole.
- Background preloading only swaps cover after image decode and track identity validation; failure or stale responses keep the default.
- MusicBrainz matching now requires reliable artist metadata and stricter title/artist similarity; unknown/ambiguous tracks use defaults rather than incorrect artwork.
- Media Player entity artwork falls back to a bundled static image, and library rows have fallback thumbnails.
- Update Vietnamese / English documentation and artwork QA tests.

## v0.9.0 — 2026-12-03

- Official AURA identity pack: eight Home Assistant brand images under the integration `brand/` directory, plus standalone hero artwork and feature icons for GitHub docs.
- Full Vietnamese and English documentation, screenshots and Marketplace/HACS/quick-config badges tailored for `khaisilk1910/media_player_cloud`.
- Installation, source setup, cover cache, multiroom, themes and known limitations documented for both languages.
- Added explicit copyright, personal-use music guidance, provider terms and limitation-of-liability information; software remains MIT-licensed.
- Added repository hygiene, issue templates, publication instructions and GitHub Actions baseline tests. No claims of actual HA/NAS/Cast production validation or Marketplace inclusion.


## v0.8.0 — 2026-12-03

- Added per-track source artwork preference: embedded MP3 ID3 APIC / FLAC PICTURE for local/NAS and matching `Song.jpg`/`Song.png` sidecars before folder cover for cloud or local sources.
- On playback, asynchronously search MusicBrainz for a high-confidence recording match and fetch front artwork through Cover Art Archive if source has none. Rate-limited, safe redirect allowlist, 1.5 MB image limit, capped disk cache and negative result TTL; never blocks playback or downloads audio.
- Cache JPEG/PNG/WebP cover images privately under `.storage/media_player_cloud_artwork/<entry_id>`, sign image URLs and push resolved cover changes to all open Lovelace cards over WebSocket. Cache invalidates automatically when track metadata changes.
- Show same cover twice: heavily blurred, darkened backdrop only behind vinyl and song identity; full-detail sharp cover on the rotating vinyl face with visible center spindle hole. Guard against late loading of previous track cover.
- Added artwork HTTP GET/HEAD security tests, MP3/FLAC parsing, safe matching and redirect tests, and Chromium visual/resize tests; 66 backend tests and prior responsive, FFT, theme and volume regressions pass.
- Online artwork availability and real Home Assistant hardware compatibility remain unverified; images may be copyrighted and require proper use.

## v0.7.0 — 2026-12-03

- Fixed the screenshot-reported Lovelace dashboard regression: vinyl, sidebar and transport overlapping inside narrow *card containers* on wide desktop viewports.
- Added per-card ResizeObserver responsive breakpoints (wide/stacked/compact/micro), independent of viewport media queries; avoid re-rendering the player/audio graphs on resize.
- Fixed grid min widths, vinyl sizing, tiny control layout, topbar popups, filters, and per-panel scrolling; retained all themes.
- Added getGridOptions() recommendation for Home Assistant Sections and dynamic masonry getCardSize().
- Added Chromium regression tests for 13 widths 280–1200px, same DOM audio instance, theme switching and menu containment. All 54 existing Python unit tests and previous Chromium smoke tests pass. Live Home Assistant dashboard deployment remains to be verified.

## v0.6.0 — 2026-12-03

- Add five distinct themes while preserving Obsidian Gold: Sapphire Night, Arctic Aurora, Amethyst Velvet, Rose Noir and light Pearl Studio.
- One-click theme picker with palette previews, accessibility labels and responsive mobile popover.
- Theme applies to the entire card and realtime FFT canvas, including controls, backgrounds, EQ, progress, cover glow, modal and lists, without reinitializing the media player.
- Persist per-integration user preference in browser localStorage; synchronize multiple same-browser cards, with a per-card default in the Lovelace visual editor / YAML (`theme:`).
- Restore sensible contrast in light mode, honor reduced motion, preserve scroll-limited source lists and existing media controls.
- Add Chromium switching, persistence/remount, same-browser sync, card editor and mobile layout tests; retain 54 backend unit tests.


## v0.5.0 — 2026-12-03

- Corrected the broken volume controls: map UI 0–100% to HA 0–1; debounce dragging; support selected speakers even before playback; report per-speaker errors and keep browser volume/mute in the shared state.
- All ten visualizer modes now use real Web Audio FFT values when PCM can be decoded. For external speakers, decode a separate silent monitor of the same stream in the active browser; do not generate fake simulated FFT. An explicit unlock action handles autoplay restrictions. Monitor pauses when dashboard is hidden to reduce traffic.
- Add a per-track Download button immediately beside Favorite; obtain a short-lived (10-minute) HMAC-signed download URL with attachment headers; local/cloud streams remain chunked without disk caching.
- Add Home Assistant native Media Browser for indexed sources, folder playlists and track playback, plus standard media-player mute, shuffle and repeat controls.
- Fix fatal `voluptuous` imports in config flow and WebSocket endpoint; correct HA action dispatch and UI feedback.
- 54 Python unit tests incl. download HEAD/Range, audio volume and native browse. Chromium smoke tests use actual sine-wave PCM to confirm nonzero FFT for both browser and silent speaker-monitor streams; live HA/speaker testing is still required.


## v0.4.0 — 2026-12-03

- Added Home Assistant local media and pre-mounted NAS (SMB/NFS) as two source types. Source paths are restricted to HA configured `media_dirs` and `/media`.
- Recursive read-only directory scanner maps subfolders to playlists and folder artwork to cover. Metadata, sizes, mtimes stored in existing library cache; background executor prevents blocking HA startup/event loop.
- Local/NAS signed HTTP stream relay supports GET, HEAD, explicit/suffix byte ranges with no full-file copies or saved music content.
- Refuses symlinks, traversal paths, unapproved folders, and direct SMB URLs; descriptive errors for missing mount, permissions and I/O failure.
- Added source forms and media directory picker to AURA card; retains all Google Drive, OneDrive, cross-dashboard sync, multiple speaker controls and scrolling playlist functions.
- Added 13 local+NAS tests, including HTTP Range, disconnected mount, security and cover; 39 unit tests total, Chromium UI / cross-dashboard smoke tests pass. Real HA/NAS/speaker verification is still necessary.


## v0.3.0 — 2026-12-03

- Add Google Drive anonymous public folder mode: users provide only the public folder URL; API key is optional (advanced).
- Recursively parse public Google Drive embedded folder HTML, detect tracks/covers/subfolders, and preserve cached library on parse/access errors.
- Relay public file downloads without writing music to Home Assistant disk; handle Google download redirects and HTML confirmation forms where possible.
- Restrict accepted Google redirect hostnames, report specific HTTP/HTML access errors, and keep legacy API-key provider mode for v0.2 sources.
- Add 12 synthetic unit tests for public metadata, downloads, redirects and failures, bringing the test count to 26.
- Public HTML parsing is unofficial: cannot guarantee availability, full metadata, Range or playback on every Cast/DLNA target; live Google/HA/real-speaker verification remains required.


## v0.2.0 — 2026-12-03

- Shared browser/speaker playback session stored in Home Assistant: play, pause, resume, stop, track, position, shuffle/repeat and selected outputs.
- WebSocket subscription pushes state to every open dashboard, with lifecycle unsubscribe/reconnect and stale-revision protection.
- Multiple speaker selection in AURA card; parallel playback/control with per-speaker failure reporting.
- Optional Home Assistant native `media_player.join` for supported multiroom audio systems, including `unjoin` on output changes.
- Remote playback state follows HA speaker state changes; speaker events are coalesced to avoid high-frequency UI updates.
- Browser stream follows the central session, with per-browser user-gesture unlock for autoplay restrictions; duplicate ended events deduplicated.
- Dedicated Stop button and centralized queue next/previous.
- Fixed-height sidebar with independently scrolling source/track lists; paginated library.
- Fixed duplicate event listener registrations when Lovelace updates the card configuration.
- Preserves v0.1 source/track cache and migrates previous single selected output.
- Added six playback unit tests, Chromium multi-card sync and long-list layout smoke test.

## v0.1.0 — 2026-12-03

- Initial Home Assistant integration, Google Drive/OneDrive cloud library scanning and media proxy, AURA UI.
