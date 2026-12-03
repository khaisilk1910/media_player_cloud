<div align="center">
  <img src="docs/assets/aura-logo-dark.png" width="470" alt="AURA Media Player Cloud" />

  <h1>Media Player Cloud — AURA Player</h1>
  <p><b>Premium music player for Home Assistant · Trình phát nhạc cao cấp cho Home Assistant</b></p>
  <p>
    <a href="README.vi.md">🇻🇳 Tiếng Việt</a> ·
    <a href="README.en.md">🇬🇧 English</a> ·
    <a href="CHANGELOG.md">Changelog</a> ·
    <a href="docs/PUBLISHING.md">Repository setup</a>
  </p>
  <p>
    <img alt="Version" src="https://img.shields.io/badge/version-v0.10.0-d4af37?style=flat-square" />
    <img alt="Home Assistant" src="https://img.shields.io/badge/Home%20Assistant-2026.11%2B-41bdf5?style=flat-square" />
    <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-83b88c?style=flat-square" />
    <img alt="Beta" src="https://img.shields.io/badge/status-Beta-e5a44f?style=flat-square" />
  </p>
</div>

![AURA dashboard preview](docs/assets/hero.jpg)

> **VI:** Tích hợp cộng đồng thử nghiệm, không phải thành phần chính thức của Home Assistant. Hình ảnh bên dưới dùng dữ liệu minh họa. Cần cài mã nguồn trước khi sử dụng nút **Add integration**.  
> **EN:** Unofficial community beta, not an official Home Assistant integration. Screenshots use sample data. Install the integration code before using **Add integration**.

## ⬇️ Install / Cài đặt nhanh

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=khaisilk1910&repository=media_player_cloud&category=integration)
[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=khaisilk1910&repository=media_player_cloud&category=integration)
[![Add integration to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=media_player_cloud)

**VI:** Marketplace/HACS mở trang repository để cài (repository có thể cần thêm vào danh sách tùy chỉnh trước). Sau khi cài và khởi động lại Home Assistant, nhấn **Add integration** để bắt đầu cấu hình. Nếu Marketplace chưa hỗ trợ repo, [cài thủ công](README.vi.md#2-cài-đặt).  
**EN:** Marketplace/HACS opens the repository for installation (you may need to add it as a custom repository first). After installation and a Home Assistant restart, **Add integration** starts setup. If the Marketplace cannot find this repository, follow the [manual install](README.en.md#2-installation).

## ✨ Features / Tính năng

| | Tiếng Việt | English |
|---|---|---|
| <img src="docs/assets/icons/cloud.svg" width="44" /> | Google Drive public URL, OneDrive Graph | Cloud libraries and playlists |
| <img src="docs/assets/icons/nas.svg" width="44" /> | NAS SMB/NFS đã mount, thư mục HA | Mounted NAS and local HA folders |
| <img src="docs/assets/icons/multiroom.svg" width="44" /> | Chọn nhiều loa, Cast/DLNA/TV | Multi-speaker selection and controls |
| <img src="docs/assets/icons/sync.svg" width="44" /> | Đồng bộ trạng thái qua WebSocket | Cross-dashboard state synchronization |
| <img src="docs/assets/icons/artwork.svg" width="44" /> | Cover nhúng, cover thư mục, tra cứu online | Embedded, folder and online artwork lookup |
| <img src="docs/assets/icons/equalizer.svg" width="44" /> | EQ 5 band, 10 visualizer, 6 theme | Sound controls and premium visuals |
| <img src="docs/assets/icons/download.svg" width="44" /> | Tải bài theo yêu cầu, stream Range | Download & byte-range streaming |
| <img src="docs/assets/icons/themes.svg" width="44" /> | Responsive 280px+, thư viện cuộn | Resize-aware responsive Lovelace card |

### Player preview / Hình ảnh thẻ

![AURA player: cover + vinyl](docs/assets/player.png)

<table><tr>
<td width="50%"><img src="docs/assets/multiroom.png" alt="Multiroom"/><br/><b>Multi-speaker / Đa loa</b></td>
<td width="50%"><img src="docs/assets/themes.png" alt="AURA themes"/><br/><b>Six themes / 6 giao diện</b></td>
</tr><tr>
<td><img src="docs/assets/sources.png" alt="Music sources"/><br/><b>Sources / Nguồn nhạc</b></td>
<td><img src="docs/assets/responsive-small.png" alt="Responsive card"/><br/><b>Responsive Lovelace</b></td>
</tr></table>

### 🎨 Default cover collection / Bộ cover mặc định

![Six bundled AURA default cover designs](docs/assets/default-covers-gallery.webp)

**VI:** Khi nhấn phát, bài hát được tải/phát trước; AURA hiển thị ngay một trong **6 cover WebP có sẵn trong tích hợp** (không cần internet). Sau đó, trình xử lý nền mới thử lấy cover đúng từ tệp/thư mục/metadata và tra cứu MusicBrainz + Cover Art Archive nếu có đủ tên bài **và nghệ sĩ đáng tin cậy**. Chỉ ảnh đã tải thành công mới thay cover mặc định. Không thấy ảnh hoặc không xác minh được → giữ ảnh mặc định. Ảnh đĩa than rõ nét, nền cùng ảnh được làm mờ. Ảnh nhạc chỉ được cache riêng, không tải file audio để cache.

**EN:** Playback starts without waiting for artwork. AURA instantly displays one of **6 bundled, lightweight WebP defaults** offline, then independently checks source/tag metadata and (only when title and artist are reliable) MusicBrainz/Cover Art Archive. The default stays in place when a match cannot be verified or an image fails to load. The vinyl image stays sharp; only its backdrop is blurred. Only artwork is cached, never audio files.

## 🧭 Documentation / Tài liệu

- **🇻🇳 [Hướng dẫn tiếng Việt — cấu hình & sử dụng](README.vi.md)**
- **🇬🇧 [English guide — setup & usage](README.en.md)**
- [Changelog](CHANGELOG.md), [Testing](TESTING.md), [Source architecture & technical notes](docs/legacy/TECHNICAL.vi.md)
- [GitHub publication and release checklist](docs/PUBLISHING.md)
- [Brand assets, icon sizes, attribution](docs/BRANDING.md)
- [Legal & copyright — VI](docs/LEGAL.vi.md) · [Legal & copyright — EN](docs/LEGAL.en.md)

## ⚠️ Important / Quan trọng

**VI:** Tải hoặc phát nhạc chỉ khi bạn có quyền sử dụng. Link Google Drive/OneDrive public **không tự động cấp quyền sao chép/phân phối**. "Chỉ dùng cá nhân" không phải ngoại lệ bản quyền phổ quát. Phải tuân thủ điều khoản nhà cung cấp, giấy phép nội dung và pháp luật tại nơi sử dụng. Phần mềm này chỉ là công cụ; không cung cấp nhạc bản quyền và không vượt DRM. Phần mã nguồn theo **MIT**; nội dung âm nhạc thuộc chủ sở hữu tương ứng. [Xem thông báo pháp lý](docs/LEGAL.vi.md).

**EN:** Only play or download media you are authorized to use. A public sharing link does **not** grant reproduction or redistribution rights. "Personal use" is not a universal copyright exception. Follow the content license, provider terms, and applicable law. This software provides no copyrighted music and does not bypass DRM. Code is **MIT licensed**; third-party content remains its owners' property. [Read legal notices](docs/LEGAL.en.md).

**Status:** Python tests and Chromium mock-browser tests cover bundled fallback artwork, asynchronous replacement and earlier functionality. Production installations, cloud providers and physical speakers still require validation. **No claim is made that Google/OneDrive, Home Assistant installations, or real speakers have been fully validated in production.**

[GitHub issues](https://github.com/khaisilk1910/media_player_cloud/issues) · [MIT LICENSE](LICENSE) · [Security policy](SECURITY.md)
