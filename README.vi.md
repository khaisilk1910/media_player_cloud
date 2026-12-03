# 🇻🇳 AURA Player — Media Player Cloud cho Home Assistant

[← Trang chính](README.md) · [English](README.en.md) · [Pháp lý & bản quyền](docs/LEGAL.vi.md)

![Giao diện AURA Player](docs/assets/hero.jpg)

**Phiên bản:** v0.10.0 (beta) · **Yêu cầu Home Assistant:** 2026.11 trở lên (theo `hacs.json`; chưa kiểm thử mọi bản patch) · **Loại:** Custom integration / Lovelace card · **Tích hợp không chính thức.**

Đây là dự án tự quản lý thư viện nhạc từ cloud, NAS và thư mục Media trong Home Assistant. Không kèm theo file nhạc hoặc tài khoản dịch vụ. Ảnh chụp giao diện sử dụng dữ liệu mô phỏng.

## 1. Tính năng

- **Nguồn nhạc:** Google Drive công khai chỉ cần URL (phương pháp không chính thức, có thể thay đổi); Google Drive API key tùy chọn; OneDrive link chia sẻ cùng Microsoft Graph `Files.Read` token; thư mục `/media`, nguồn NAS đã mount SMB/NFS.
- **Thư viện tự động:** quét folder con làm playlist, tìm kiếm bài hát/nghệ sĩ, yêu thích, cập nhật định kỳ từ 5–1440 phút, cache metadata và giữ dữ liệu cũ nếu lần quét thất bại.
- **Phát nhạc:** stream từng khối qua Home Assistant; hỗ trợ HTTP Range khi nguồn/thiết bị cho phép; không cache toàn bộ bài nhạc. Có nút tải bài riêng bên cạnh nút tim.
- **Điều khiển:** play/pause/stop/next/previous/seek/volume/mute/shuffle/repeat; chọn một hoặc nhiều entity `media_player` Cast, DLNA, TV đã được Home Assistant nhận diện. Một số lệnh tùy khả năng của thiết bị.
- **Đồng bộ màn hình:** Home Assistant giữ phiên phát, thẻ Lovelace trên các thiết bị cập nhật qua WebSocket. Multiroom đồng pha chỉ khi hệ loa thực sự hỗ trợ nhóm; loa khác hệ có thể lệch.
- **Đĩa than và cover:** lấy ảnh nhúng trong MP3/FLAC local, ảnh cùng tên/từ folder, sau đó tìm album qua MusicBrainz / Cover Art Archive khi có đủ metadata. Nền cover mờ, mặt đĩa nét và có lỗ tâm. Có cache ảnh giới hạn, không tải lại mỗi lần.
- **Giao diện:** 6 theme, đĩa than xoay, 10 visualizer dựa trên FFT, EQ 5 band, preamp, compressor, balance, card tự đổi layout theo chiều rộng thẻ, danh sách dài có cuộn riêng.
- **Tích hợp Home Assistant:** config flow, options, media-player entity, Media Browser, thẻ Lovelace và card editor. Tự đăng ký resource trong storage mode; YAML mode thêm resource thủ công.

## 2. Cài đặt

**Cách A — Marketplace (Home Assistant mới) / HACS (nếu dùng):**

[![Open Marketplace repository](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=khaisilk1910&repository=media_player_cloud&category=integration)

[![Open HACS repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=khaisilk1910&repository=media_player_cloud&category=integration)

Mở repository, thêm **custom repository** loại `Integration` nếu repo chưa nằm trong danh mục, cài rồi khởi động lại Home Assistant. Link chỉ dẫn tới trang repository, không có nghĩa là repo đã được duyệt vào danh mục mặc định.

**Cách B — Thủ công:** tải release/source từ [repository](https://github.com/khaisilk1910/media_player_cloud), sao chép **nguyên thư mục** `custom_components/media_player_cloud/` vào `<HA config>/custom_components/media_player_cloud/`, khởi động lại HA. Giữ nguyên cả `frontend`, `brand`, `translations` và các file Python.

**Thêm integration sau khi cài:**

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=media_player_cloud)

Hoặc vào **Settings → Devices & services → Add integration → Media Player Cloud**. Chọn loa/TV muốn phát, điền URL Home Assistant mà loa truy cập được (ví dụ `http://192.168.1.20:8123`). URL không được là `localhost` khi dùng với loa mạng.

**Thêm thẻ:** Dashboard → Edit → Add card → **AURA Player · Media Player Cloud**. Nếu resource ở YAML mode, thêm:

```yaml
lovelace:
  resource_mode: yaml
  resources:
    - url: /media_player_cloud_static/aura-player-card.js?v=0.10.0
      type: module
```

Cấu hình thẻ thủ công nếu cần:

```yaml
type: custom:aura-player-card
title: AURA Player
theme: sapphire # gold, sapphire, aurora, amethyst, rose, pearl
show_visualizer: true
```

## 3. Thêm nguồn nhạc

| Nguồn | Cần nhập | Lưu ý |
|---|---|---|
| Google Drive public | Tên và URL thư mục `drive.google.com/drive/folders/...` | Chia sẻ `Anyone with link – Viewer`; trình quét HTML không phải API chính thức, có thể bị chặn hoặc thay đổi |
| Google Drive API | URL + API key tùy chọn | Dùng khi muốn quét qua Google Drive API; API key không cấp quyền cho thư mục riêng tư |
| OneDrive | Link chia sẻ + Graph access token | Token thường hết hạn; bản này chưa có tự động refresh OAuth2 |
| Home Assistant | `/media/music` | Chỉ nhận thư mục Media được HA cho phép |
| NAS mount | `/media/NAS_Music` | Mount NAS trước qua Settings → System → Storage (Usage: Media), không dùng `smb://` trực tiếp |

Chọn **Nguồn nhạc → Thêm**, loại nguồn, tên, URL/đường dẫn và chu kỳ quét; chọn **Quét lại** nếu muốn cập nhật ngay. Thư mục con tạo danh sách phát theo cây folder. Nhạc chỉ đọc từ nguồn lúc phát; metadata và ảnh bìa nhỏ có thể được lưu trong `.storage`.

### NAS / thư mục khác

- Với **Home Assistant OS**, Settings → System → Storage → Add storage → SMB/CIFS hoặc NFS → `Usage: Media` → ví dụ `NAS_Music`. Sau đó sử dụng đường dẫn `/media/NAS_Music`.
- Với **Home Assistant Container**, mount thư mục vào container, thí dụ `/srv/music:/media/music:ro`; nhập **đường dẫn trong container**.
- Với thư mục ngoài `/media`, cấu hình media dirs rồi khởi động lại Home Assistant:

```yaml
homeassistant:
  media_dirs:
    local: /media
    music: /config/music
```

## 4. Thiết bị phát, âm lượng và visualizer

Bộ chọn loa sử dụng danh sách entity `media_player` đã thêm trong options của integration. Bạn có thể đánh dấu nhiều loa và chọn phát. Chỉnh âm lượng 0–100% được chuyển sang `volume_level` 0–1 theo Home Assistant. Nếu loa không hỗ trợ lệnh hoặc mạng không truy cập stream, AURA phải báo lỗi; không có bảo đảm đồng bộ âm thanh chính xác giữa các hãng.

10 visualizer phân tích PCM của luồng đang mở trong trình duyệt. Khi phát sang loa ngoài, thẻ có thể mở một luồng phân tích thứ hai **im lặng**. Nếu trình duyệt từ chối autoplay/CORS/codec, phổ thời gian thực sẽ không hiển thị; luồng song song tiêu tốn thêm băng thông và không phản ánh thời điểm âm thanh phát ra tại loa.

## 5. Cover và cache

Khi chọn bài, ưu tiên: **ảnh nhúng ID3/FLAC → ảnh theo tên bài → ảnh folder → MusicBrainz/Cover Art Archive nếu đối chiếu được**. Khi ảnh tìm được, nền sau đĩa làm mờ để dễ đọc thông tin; đĩa than dùng ảnh rõ nét với lỗ giữa. Tra cứu online diễn ra nền và không chặn việc phát nhạc. Ảnh album trên internet có thể được bảo hộ bản quyền, không được tự ý tái phân phối.

## 6. Sáu theme và responsive

![6 theme](docs/assets/themes.png)

`gold` (Obsidian Gold), `sapphire` (Sapphire Night), `aurora` (Arctic Aurora), `amethyst` (Amethyst Velvet), `rose` (Rose Noir), `pearl` (Pearl Studio). Bộ chọn nhớ lựa chọn trên trình duyệt; không ảnh hưởng phiên phát. Thẻ nhận kích thước thực qua `ResizeObserver`, đổi hai cột thành một cột khi hẹp, hỗ trợ từ khoảng 280px và giữ danh sách cuộn riêng.

![Card hẹp](docs/assets/responsive-small.png)

## 7. Nâng cấp / gỡ / xử lý lỗi

- Sao lưu Home Assistant trước khi cập nhật. Thay **toàn bộ** `custom_components/media_player_cloud/` rồi khởi động lại; làm mới frontend, kiểm tra URL `?v=0.10.0` nếu dùng resources YAML.
- Không xóa `.storage/media_player_cloud.*` khi cập nhật nếu muốn giữ thư viện/cấu hình. Gỡ integration trong **Settings → Devices & services**, rồi xóa thư mục custom component khi cần. Trước khi xóa cache ảnh/metadata, sao lưu nếu cần.
- **Không tìm thấy thẻ:** kiểm tra resource, hard refresh, lỗi Console trình duyệt.
- **Loa không phát:** kiểm tra loa có thể truy cập URL nội bộ của HA; thử MP3 chuẩn trước, kiểm tra hỗ trợ `play_media` và codec.
- **Google Drive không quét:** xác nhận quyền public; Google có thể đổi trang/chặn tải.
- **OneDrive 401:** token hết hạn; tạo token mới.
- **Cover sai/thiếu:** cung cấp metadata rõ hơn, thêm file `folder.jpg`/`Song.jpg`; không có bản nhạc nào được tự động tải về ổ đĩa.
- **Log:** Settings → System → Logs; tránh chia sẻ token/API key hoặc URL stream còn hiệu lực. Mô tả lỗi và ghi rõ phiên bản HA, model loa trong [Issues](https://github.com/khaisilk1910/media_player_cloud/issues).

## 8. Giới hạn, pháp lý và miễn trừ

- Phiên bản beta chưa xác nhận trên mọi hệ thống HA/NAS/Cast/DLNA/TV thực. Nhà cung cấp có thể thay đổi API, quyền truy cập, giới hạn hoặc chính sách của họ.
- Nút tải nhạc là công cụ **chỉ dùng khi bạn có quyền hợp pháp**; việc một link công khai truy cập được **không đồng nghĩa** bạn được tải/phân phối tác phẩm. Khuyến nghị sử dụng cá nhân không phải giấy phép bản quyền hay quyền miễn trừ theo pháp luật. Không tải nội dung DRM hoặc vượt giới hạn dịch vụ.
- Người dùng tự chịu trách nhiệm về nội dung, quyền sở hữu, bảo mật token, chi phí mạng và tuân thủ luật/điều khoản của Google, Microsoft, MusicBrainz và Cover Art Archive. Nhà phát triển không cung cấp hay xác nhận quyền sử dụng bất kỳ tác phẩm nào.
- Dự án **không liên kết hoặc được Home Assistant/Google/Microsoft chứng thực**. Phần mềm được cung cấp **“AS IS”**, không bảo đảm hoạt động/không gián đoạn, theo giấy phép [MIT](LICENSE); xem [miễn trừ đầy đủ](docs/LEGAL.vi.md).

[GitHub](https://github.com/khaisilk1910/media_player_cloud) · [Báo lỗi](https://github.com/khaisilk1910/media_player_cloud/issues) · [Thay đổi](CHANGELOG.md)


## Cover mặc định và ưu tiên phát nhạc (v0.10.0)

- Bắt đầu phát từ Google Drive, OneDrive, NAS hoặc Home Assistant **không phải đợi tìm ảnh**.
- Thẻ lập tức hiển thị một trong **6 ảnh WebP mặc định** đi kèm mã nguồn. Các hình này hoạt động khi mất internet, phân bổ cố định theo ID bài hát và không tăng tải lúc khởi động Home Assistant.
- Khi nguồn có `cover.jpg`, `folder.jpg`, ảnh riêng theo tên bài, hoặc ảnh nhúng MP3/FLAC, hệ thống ưu tiên ảnh nguồn.
- Không có ảnh nguồn: thử tìm qua MusicBrainz và Cover Art Archive **chỉ khi có tên bài và nghệ sĩ đáng tin cậy**. Bài "Không rõ nghệ sĩ" hoặc kết quả nhập nhằng giữ nguyên ảnh mặc định, không đoán ảnh tùy ý.
- Cover thật chỉ thay thế **sau khi tải và giải mã thành công**; nếu thất bại, tiếp tục dùng ảnh mặc định. Khi chuyển bài, yêu cầu cover cũ không được phép ghi đè bài mới.
- Nền phía sau album hiển thị ảnh mờ, ảnh trên đĩa than sắc nét, có lỗ tâm. Danh sách bài dùng ảnh mặc định nếu chưa có bìa riêng.

![Bộ 6 cover mặc định](docs/assets/default-covers-gallery.webp)
