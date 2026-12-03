# Publishing to `khaisilk1910/media_player_cloud`

This repository was confirmed empty when the v0.10.0 package was prepared. The zip contains the **repository root** (do not upload a nested folder).

## One-time GitHub upload

1. Open <https://github.com/khaisilk1910/media_player_cloud> and ensure the repository is empty or that you are on the intended branch.
2. Extract `Media_Player_Cloud_AURA_v0.10.0_GitHub_Ready.zip` on your computer.
3. GitHub web interface: **Add file → Upload files** (for a brand-new empty repo you may upload the files via Git CLI for reliable preservation of nested directories). Include hidden folders `.github/`, `.gitignore`, `.gitattributes`, `.editorconfig`.
4. Preferred from the extracted **root**:

   ```bash
   git init
   git branch -M main
   git add .
   git commit -m "Release AURA Media Player Cloud v0.10.0"
   git remote add origin https://github.com/khaisilk1910/media_player_cloud.git
   git push -u origin main
   ```

   If the remote is not empty, clone it first and copy files into that clone; do not force-push over existing work.
5. Optional but recommended: GitHub **Releases → Draft a new release**, tag `v0.10.0`, attach the ZIP and link to changelog.
6. In the repository **Settings → General → Social preview**, upload `docs/assets/hero.jpg` (GitHub may crop the 1280×640 image; optional crop to 1280×640 is already prepared).
7. Repository **About** description suggestion: `Premium cloud & NAS music player for Home Assistant · Lovelace · Multiroom · Realtime visualizer · 6 themes`.
8. Enable Issues and GitHub Actions. Review MIT license, copyright disclaimers and code security before public release.

## Marketplace / HACS availability

- Publishing to GitHub does **not automatically guarantee** inclusion in the default Marketplace catalog. Users may need to add this repo as a **custom repository** under the `Integration` category.
- Modern Home Assistant can use brand images from `custom_components/media_player_cloud/brand/` once installed (supported since HA 2026.3). HACS documents the same local-brand requirement.
- The My Home Assistant Marketplace and HACS badges point at the repository, but work only if the respective system supports/has installed that repository. The Add Integration badge is useful **after installation and restart**, not a file installer.
- All runtime integration files must remain in `custom_components/media_player_cloud/`; do not move Python files to the root.

## Before release

- [ ] Replace placeholder/old files in target repository safely; do not commit secrets or `.storage` data.
- [ ] Confirm `custom_components/media_player_cloud/manifest.json` has accurate `documentation`, `issue_tracker`, `codeowners`, `version`.
- [ ] Ensure `hacs.json` and `brand/icon.png` exist.
- [ ] Run `python -m pytest -q tests` and `node --check custom_components/media_player_cloud/frontend/aura-player-card.js`.
- [ ] Install on a **test** Home Assistant instance, verify config flow, resource registration, media player entity, actual cloud/NAS scans and audio devices.
- [ ] Verify Internet cover lookup respects service terms and content licensing; no copyright guarantees.
- [ ] Test release tag and zip retrieval in custom Marketplace/HACS before announcing general availability.

## Documentation references

- [Home Assistant brands](https://developers.home-assistant.io/docs/core/integration/brand_images/)
- [HACS integration structure](https://www.hacs.xyz/docs/publish/integration/)
- [My Home Assistant quick links](https://my.home-assistant.io/create-link/)
