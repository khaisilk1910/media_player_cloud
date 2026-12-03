# AURA · Media Player Cloud for Home Assistant

**Bản thử nghiệm mã nguồn v0.8.0 · 03/12/2026** — Giao diện dựa trên file HTML AURA Player được cung cấp, đã chuyển thành Lovelace custom card độc lập với CDN. Đã qua các phép thử giả lập Python/Chromium (bao gồm luồng WAV thật để đo FFT), nhưng chưa được kiểm chứng trên một máy Home Assistant thực tế hoặc thiết bị Cast/DLNA thực.

## Các thành phần đã triển khai

- **Tích hợp Home Assistant `media_player_cloud`:** cài từ GUI (config flow), chọn các entity `media_player` đầu ra (Cast, DLNA, TV nếu đã có integration riêng trong Home Assistant), chỉnh các tùy chọn sau khi cài, tạo entity `media_player` điều khiển trung gian.
- **Cloud sources:** thêm/sửa/xóa/rescan từ thẻ AURA. Google Drive sử dụng **link thư mục công khai, không cần API key** (có hỗ trợ API key tùy chọn); OneDrive dùng **link chia sẻ + Microsoft Graph access token** có quyền `Files.Read`. Nhận folder con đệ quy thành các playlist theo đường dẫn.
- **Nguồn nhạc offline Home Assistant/NAS:** dùng thư mục `/media` hoặc các đường dẫn đã được khai báo trong `homeassistant.media_dirs`. NAS SMB/CIFS và NFS cần được Home Assistant OS/host mount trước. Thêm/sửa/xóa/đồng bộ nguồn qua giao diện, quét folder đệ quy, phát HTTP Range tại chỗ, không sao chép hay cache âm thanh.
- **Đồng bộ & cache:** danh mục metadata lưu trong `.storage/media_player_cloud.<entry_id>`, được nạp nhanh khi khởi động; quét nền sau 25 giây và theo chu kỳ 5–1440 phút. Đối chiếu tệp mới/xóa/sửa; giữ favorites; khi quét lỗi giữ danh mục cũ và lưu mã lỗi/timestamp.
- **Không lưu bài nhạc xuống thiết bị HA:** stream HTTP từng khối 64 KiB qua endpoint URL có chữ ký HMAC, có hỗ trợ Range để seek (tùy provider và loa). Lưu metadata, khóa nguồn, secret URL và cache **ảnh cover nhỏ** tại HA; **không lưu nhạc**.
- **Phiên phát tập trung và nhiều màn hình:** Home Assistant giữ bài hiện tại, trạng thái play/pause/stop, vị trí phát, danh sách loa, chế độ shuffle/repeat; WebSocket `media_player_cloud/subscribe` đẩy sự kiện tới mọi thẻ Lovelace đang mở (điện thoại, tablet, máy tính), không cần chờ refresh 30 giây. Khi nhấn phát trên một máy, các máy khác cập nhật trạng thái ngay. Nếu phát bằng trình duyệt, từng trình duyệt tải stream riêng và thử tự phát theo cùng vị trí; trình duyệt có chính sách chặn autoplay sẽ hiện nút **Bật âm thanh trên thiết bị này** để người dùng tự cho phép. Không bảo đảm đồng bộ âm thanh chính xác tới mức mẫu giữa các trình duyệt.
- **Đầu ra đa loa:** bộ chọn thiết bị dạng checkbox, chọn một/nhiều loa đã khai báo trong cấu hình; phát bằng `play_media` gần đồng thời, phát/tạm dừng/dừng/tua/volume/mute tới các loa được chọn, kể cả đặt âm lượng trước lúc bắt đầu phát. Nút **■ Dừng** riêng; chuyển từ loa sang trình duyệt sẽ dừng loa cũ. Mỗi loa gặp lỗi có thể được báo riêng; loa phát thành công vẫn tiếp tục.
- **Ghép nhóm multiroom tùy chọn:** khi chọn từ 2 loa, bật **Đồng bộ nhóm multiroom** để gọi `media_player.join` của Home Assistant; chỉ có tác dụng khi hệ loa/giao thức của nhà sản xuất thực sự hỗ trợ đồng bộ nhóm. Với loa Cast và DLNA hỗn hợp, không có bảo đảm chơi đồng pha. Khi chuyển chế độ, gửi `unjoin` để tách thành viên cũ; lỗi được báo cụ thể.
- **Danh sách dài:** sidebar giới hạn chiều cao 710px desktop / 575px mobile; vùng bài hát và nguồn nhạc cuộn độc lập bằng `overflow-y:auto`. Thư viện chia trang 120 bài/lượt và nút **Hiển thị thêm**, hạn chế ảnh hưởng khi thư viện rất lớn.
- **Player:** sáu theme giao diện (theme gốc Champagne Gold và 5 theme mới), nút tải nhạc ngay cạnh nút Tim trong từng dòng, cover theo bài hát (ảnh tên trùng file, ảnh `cover.jpg`/`folder.jpg`/`front.jpg` hoặc nhúng trong MP3/FLAC nguồn local/NAS), tra cứu MusicBrainz/Cover Art Archive khi nguồn không có ảnh phù hợp, nền cover làm mờ và đĩa than giữ ảnh nét, đĩa vinyl, 10 kiểu visualizer, EQ 5 band có preset, tiền khuếch đại (preamp), cân bằng stereo L/R và bộ nén dynamics, phát trong trình duyệt, cast sang entity đầu ra, tra cứu nhạc, favorites, bộ lọc nguồn/folder.
- **Thẻ Lovelace:** tự thêm JS resource nếu Lovelace ở *storage mode*, có card picker (`aura-player-card`) và trình soạn cấu hình giao diện.
- **Home Assistant Media Browser:** duyệt nguồn, playlist là thư mục con và bài hát trực tiếp từ entity `media_player` theo cấu trúc chỉ mục đã lưu; có các thao tác chuẩn Play, Pause, Stop, Seek, Next, Previous, Shuffle, Repeat, Volume Set và Volume Mute.
- **Âm lượng v0.5.0:** thanh 0–100% đổi sang `volume_level` 0–1 cho Home Assistant; thay đổi gửi tới tất cả loa đang chọn, không cần chờ phát nhạc; trạng thái âm lượng/mute trong trình duyệt được lưu trong phiên Home Assistant và đồng bộ sang thẻ khác. Lệnh thất bại sẽ hiển thị báo lỗi thay vì bỏ qua.
- **Sóng nhạc FFT v0.5.0:** 10 kiểu visualizer dùng phổ FFT của luồng audio đang phát thay cho dữ liệu mô phỏng. Khi chọn loa ngoài, trình duyệt mở một luồng phân tích **im lặng** độc lập (không gửi âm thanh kép ra loa) và dùng Web Audio Analyser; có thể phải nhấn **Bật sóng realtime** nếu trình duyệt chặn autoplay. Nếu không phân tích được, giao diện báo không có dữ liệu thật.
- **Tải xuống:** nút tải cạnh nút Tim xin link ký HMAC có hạn 10 phút để tải riêng bài, có `Content-Disposition: attachment`; endpoint hỗ trợ HTTP Range và không lưu thêm bản nhạc trong Home Assistant. Việc tải xuống được người dùng chủ động lưu trên thiết bị của họ.
- **Mã lỗi nguồn:** `AUTH_DENIED`, `SOURCE_NOT_FOUND`, `NETWORK`, `RATE_LIMIT`, `BAD_RESPONSE`, `SOURCE_TOO_LARGE`…; log kèm source id rút gọn, không in API key/token.

## Cover bài hát v0.8.0 — Nền ảnh mờ + đĩa than ảnh sắc nét

**Thứ tự lấy ảnh khi chọn bài:**

1. Ưu tiên ảnh nhúng trong metadata của file **MP3 (ID3v2.3/v2.4 APIC)** hoặc **FLAC (PICTURE)** từ Home Assistant/NAS. Chỉ đọc các khối metadata đầu file, không tải toàn bộ bài vào bộ nhớ.
2. Nếu file không có ảnh nhúng: ưu tiên ảnh bên cạnh có **cùng tên bài** (`Tên bài.jpg`, `.jpeg`, `.png`, `.webp`) rồi đến `cover.jpg`, `folder.jpg`, `front.jpg`, `album.jpg` theo dữ liệu đã quét. Cả nguồn Google Drive công khai/API và OneDrive cũng hỗ trợ tra ảnh cạnh file/thư mục.
3. Khi **không có cover từ nguồn**: Home Assistant hỏi **MusicBrainz Recording Search**, đối chiếu tên bài/nghệ sĩ và thử lấy ảnh đúng bản phát hành ở **Cover Art Archive**; chỉ nhận khi đủ độ tin cậy. Không chọn ngẫu nhiên một ảnh từ kết quả tìm kiếm. Nếu tên bài phổ biến và không có nghệ sĩ để phân biệt thì giữ placeholder thay vì ghép sai.

**Hiển thị:** Một ảnh cover đã tải thành công sẽ được dùng ở hai nơi trong khu vực đĩa than và tên bài: một lớp nền phóng to và `blur(30px)` với lớp phủ giúp đọc rõ chữ, và một ảnh **không làm mờ** nằm giữa đĩa vinyl tròn có lỗ tâm. Đổi bài hủy ảnh nền cũ ngay; callback trả về muộn không được phép gắn ảnh của bài trước. Cùng lúc WebSocket đẩy cover mới tới các dashboard đang mở. Tất cả sáu theme và responsive 280–1200px vẫn được giữ nguyên.

**Cache & hiệu năng:** Chỉ tìm cover **khi phát/chọn bài** và chạy trong tác vụ nền; phát nhạc không chờ tra ảnh internet. Cache ảnh (`JPEG/PNG/WebP`, tối đa 1,5 MB/ảnh) nằm trong `.storage/media_player_cloud_artwork/<entry_id>/`, riêng biệt với thư viện nhạc; metadata/cache được giới hạn 350 mục (các mục cũ được loại bỏ), không tải lại ảnh ở mỗi lần Play. Nếu không tìm thấy, ghi nhớ kết quả 24 giờ; lỗi mạng tạm thời thử lại sau 5 phút. Khi file nguồn bị thay đổi, cache ảnh tương ứng được xác thực lại. URL ảnh riêng chỉ có hiệu lực với chữ ký HMAC và thời hạn; ảnh cache được trả bằng endpoint `/api/media_player_cloud/artwork/...`.

**Quyền riêng tư và hạn chế:** Tên bài hát và nghệ sĩ **có thể được gửi tới MusicBrainz** để tìm ảnh; dữ liệu âm thanh không được gửi. Cover Art Archive do cộng đồng biên tập và ảnh vẫn thuộc bản quyền của chủ sở hữu tương ứng. Ảnh từ internet không chắc luôn có, nhất là file ghi thiếu tên nghệ sĩ hoặc các bản phát hành ít phổ biến. Metadata nhúng **M4A/MP4**, MP3 ID3v2.2, ảnh nhúng trong file cloud chưa được giải mã tự động trong phiên bản này; cloud vẫn ưu tiên ảnh nằm cạnh file. Dịch vụ ngoài hoặc chính sách hạn mức có thể thay đổi. Tham khảo: [MusicBrainz API](https://musicbrainz.org/doc/MusicBrainz_API), [Cover Art Archive API](https://musicbrainz.org/doc/Cover_Art_Archive/API).

![Minh họa cover nguồn/online khi thẻ rộng 1200px (ảnh cover mẫu để thử giao diện)](preview-cover-1200.png)

![Minh họa cover khi thẻ hẹp 500px](preview-cover-500.png)

## Responsive v0.7.0 — sửa hiện tượng vinyl đè danh sách khi thẻ hẹp

- Thẻ hiện theo dõi **chiều rộng thật của chính custom card** qua `ResizeObserver`, thay vì dựa riêng trên `@media(max-width:...)` của toàn cửa sổ trình duyệt. Điều này quan trọng trong Lovelace Sections, Masonry, Grid, Vertical/Horizontal Stack, sidebar và khi người dùng thay đổi số cột dashboard.
- **Từ 950px trở lên**: bố cục hai cột như thiết kế AURA gốc. **510–949px**: chuyển sang hai panel xếp dọc. **350–509px**: phiên bản compact. **Dưới 350px**: phiên bản micro với hai hàng nút điều khiển để không chồng lấn.
- Đĩa vinyl giới hạn kích thước theo bề ngang panel; nội dung tên bài, thanh âm lượng, thanh tìm kiếm, tabs và các nút cắt/tràn được co giãn theo vùng còn lại; bộ chọn loa và theme không còn tràn mép ở cột hẹp.
- Sidebar giữ chiều cao riêng **710px khi hai cột**, **575px khi một cột**, **525px ở cột cực hẹp**; danh sách bài và danh sách nguồn cuộn bên trong, không kéo dài theo số file nhạc.
- **Không tái dựng player khi resize**: `ResizeObserver` chỉ cập nhật thuộc tính bố cục; không tháo audio element, không hủy FFT, không mất playlist, không bắt đầu lại bài đang chơi. CSS hỗ trợ `@container` làm dự phòng khi quan sát kích thước chưa kịp chạy.
- `getGridOptions()` trả về khuyến nghị 12 cột, tối thiểu 9 cột để hỗ trợ Sections View. Nếu muốn thu hẹp thẻ hơn nữa, vẫn có bố cục micro; nên dùng lựa chọn **Fit height to content** khi chỉnh chiều cao thủ công.
- Kiểm thử Chromium với **13 chiều rộng thực của thẻ từ 280px đến 1200px, viewport luôn 1500px**, có kiểm tra hai panel không chồng lấn, canvas/cover/controls nằm đúng panel, list cuộn, popup không vượt ranh giới, audio element không bị tạo lại, và sáu theme không bị ảnh hưởng. 66 backend unit test và các kiểm thử volume/multiroom/FFT/theme trước đó vẫn qua.

![Bố cục khi thẻ Lovelace rộng 500px](preview-responsive-500.png)

![Bố cục khi thẻ Lovelace rộng 280px](preview-responsive-280.png)

## Themes AURA v0.6.0 — 5 giao diện mới, giữ theme gốc

Chọn **nút biểu tượng bảng màu 🎨** ở góc phải trên thẻ (cạnh nút tải lại), sau đó chọn một trong 6 giao diện:

| ID | Theme | Bảng màu | Phong cách |
|---|---|---|---|
| `gold` | Obsidian Gold *(gốc)* | Đen than + Champagne | Cổ điển, Hi-Fi |
| `sapphire` | Sapphire Night | Navy + xanh sapphire | Công nghệ, studio |
| `aurora` | Arctic Aurora | Đen ngọc + cyan | Cực quang, hiện đại |
| `amethyst` | Amethyst Velvet | Tím than + tím lavender | Lounge, sang trọng |
| `rose` | Rose Noir | Đỏ mận + hồng phấn | Jazz, mềm mại |
| `pearl` | Pearl Studio | Kem ngà + đồng | Sáng, tối giản |

- Theme đổi trực tiếp bằng CSS variables: nền, tấm kính, màu chữ, phím phát, thanh âm lượng, trạng thái chọn, LED waveform/canvas, slider EQ, modal thêm nguồn. Không xây dựng lại audio graph, thư viện hoặc phiên phát.
- **Ghi nhớ trên trình duyệt:** lựa chọn lưu trong `localStorage`, phân biệt theo `entry_id`. Các thẻ cùng integration và cùng trình duyệt đồng bộ màu qua sự kiện; khi mở lại dashboard ở trình duyệt đó vẫn giữ theme. Trình duyệt trên thiết bị khác có thể chọn màu riêng.
- **Mặc định cho dashboard / máy mới:** Dashboard → Edit card → chọn **Theme mặc định cho dashboard** trong trình chỉnh sửa thẻ, hoặc sửa YAML:

  ```yaml
  type: custom:aura-player-card
  title: AURA Player
  theme: sapphire  # gold, sapphire, aurora, amethyst, rose, pearl
  show_visualizer: true
  ```

- Theme mặc định trong cấu hình được áp dụng nếu trình duyệt đó chưa lưu lựa chọn cá nhân. Thay đổi theme mặc định từ card editor sẽ cập nhật lại thẻ đang xem. **Chỉ lưu sở thích giao diện ở trình duyệt, không phải đồng bộ theme giữa điện thoại/máy tính**; điều khiển phát nhạc vẫn đồng bộ bằng WebSocket như trước.
- Bộ chọn hỗ trợ màn hình nhỏ và `prefers-reduced-motion`. Không sử dụng CDN hoặc thư viện màu mới. Xem `preview-theme-*.png` và `themes-gallery.png` để so sánh.

## Cài đặt thủ công để thử

1. Sao chép `custom_components/media_player_cloud/` vào `<config>/custom_components/media_player_cloud/` của Home Assistant.
2. Khởi động lại Home Assistant. Vào **Settings → Devices & services → Add Integration → Media Player Cloud**.
3. Chọn loa/TV đã được Home Assistant nhận dạng, ví dụ `media_player.living_room`. Nếu loa không truy cập được địa chỉ nội bộ HA, nhập **Home Assistant URL accessible by speakers**, chẳng hạn `http://192.168.1.20:8123` (thay địa chỉ cho đúng).
4. Vào **Dashboard → Edit → Add card**, tìm **AURA Player · Media Player Cloud**. Nếu dùng Lovelace resource YAML, thêm resource thủ công:

   ```yaml
   lovelace:
     resource_mode: yaml
     resources:
       - url: /media_player_cloud_static/aura-player-card.js?v=0.8.0
         type: module
   ```

   Sau đó tải lại resource và trình duyệt. Với storage mode, tích hợp đăng ký resource tự động sau khi HA hoàn tất khởi động.
5. Trong thẻ → **Nguồn nhạc** → **Thêm** → chọn Google Drive public (chỉ dán link), OneDrive (cần token) hoặc thư mục HA/NAS đã mount; chọn chu kỳ quét. Nhấn **Quét lại** khi cần.
6. Trong danh sách, bấm nút **⤓ Tải bài** bên cạnh **♥ Yêu thích** để tải một bài riêng; link tải được tạo mới và hết hạn sau 10 phút. Bấm menu **Chọn thiết bị phát** trên góc phải thẻ. Để trống loa để phát trên trình duyệt; hoặc tích chọn 1/nhiều loa, tùy chọn **Đồng bộ nhóm multiroom** (chỉ khi thiết bị hỗ trợ), rồi bấm ▶ hoặc chọn bài để phát. Bấm **Ⅱ** để tạm dừng, **■** để dừng trên tất cả đầu ra đang phát. Nếu muốn chuyển nơi phát, chọn lại loa rồi bấm ▶.
7. Bấm nút **bảng màu** ở góc phải để đổi theme tức thì; lựa chọn tự lưu trên trình duyệt. Kéo thanh âm lượng khi chọn một/nhiều loa, ngay cả khi chưa bắt đầu phát; mức 0–100% được HA xử lý thành 0–1. Nút loa bên trái thanh dùng bật/tắt tiếng. Mở cùng dashboard ở máy khác và kiểm tra tiêu đề bài, play/pause/stop và lựa chọn loa đồng bộ ngay. Khi mở ở trình duyệt mới, có thể phải bấm **Bật âm thanh trên thiết bị này** một lần vì hạn chế autoplay của trình duyệt.

## Nâng cấp từ bản trước lên v0.8.0

1. Thay thế **toàn bộ** thư mục `custom_components/media_player_cloud/` bằng bản v0.8.0, không trộn file JS cũ và Python mới.
2. Khởi động lại Home Assistant. Resource Lovelace ở chế độ storage được tự cập nhật thành `aura-player-card.js?v=0.8.0`; nếu dùng YAML hãy đổi URL resource cũ sang `?v=0.8.0`.
3. Hard-refresh dashboard (Ctrl+Shift+R) hoặc đóng mở ứng dụng để trình duyệt không giữ JS cũ. Dữ liệu `sources`, `tracks` và khóa secret cũ được giữ; trường `selected_output` được tự chuyển thành mảng `selected_outputs`.
4. Cấu hình loa trong **Settings → Devices & services → Media Player Cloud → Configure** trước khi chọn nhiều loa. Nếu có nhiều khu vực, kiểm thử từng loa riêng trước khi ghép nhóm multiroom.

## Nguồn nhạc offline và NAS (v0.4.0)

Từ v0.4.0 có thêm hai loại nguồn **Home Assistant / Local** và **NAS đã mount (SMB/NFS)** trong **Nguồn nhạc → Thêm**. Cả hai đọc *đường dẫn thư mục nội bộ Home Assistant*, không chấp nhận trực tiếp `smb://`, đường dẫn UNC hoặc `nfs://` vì ứng dụng không tự mount NAS và không lưu mật khẩu NAS.

### A. Thư mục nhạc lưu trong Home Assistant

- **Home Assistant OS:** chép nhạc vào `/media/music` (cần tạo thư mục `music` trong `/media` trước). Trên HA OS, thư mục `/media` được tạo sẵn.
- **Home Assistant Container:** mount thư mục của host vào container, ví dụ Docker bind mount `/srv/my_music:/media/music:ro`, rồi nhập `/media/music` trong AURA. Đường dẫn của **host** không dùng trực tiếp trong AURA.
- **Thư mục khác ngoài `/media`:** khai báo trong `configuration.yaml` và khởi động lại Home Assistant:

  ```yaml
  homeassistant:
    media_dirs:
      local: /media
      collection: /config/music
  ```

  Khi đã khai báo, AURA cho phép chọn `/config/music` và các thư mục con qua hộp **Chọn thư mục Media đã cấu hình**. Không cho phép chọn toàn bộ `/config` hoặc `.storage`. Cần bảo đảm đường dẫn tồn tại và Home Assistant được phép đọc.

### B. NAS Synology/QNAP/TrueNAS hoặc SMB/NFS

1. Vào **Settings → System → Storage → Add storage** trong Home Assistant OS.
2. Chọn **Samba/Windows (CIFS)** hoặc **Network File System (NFS)**; nhập host NAS, tên share/đường dẫn NFS, tài khoản đọc file nếu NAS yêu cầu.
3. Chọn **Usage = Media**, đặt tên ví dụ `NAS_Music` rồi nhấn **Connect**. Home Assistant OS cung cấp thư mục `/media/NAS_Music` (tên dựa trên tên Storage đặt ở bước này).
4. Trong thẻ AURA: **Nguồn nhạc → Thêm → NAS đã kết nối vào HA (SMB/NFS)** → nhập tên nguồn, chọn `/media/NAS_Music` hoặc điền thư mục con như `/media/NAS_Music/Lossless` → **Lưu nguồn**.
5. Folder con tự tạo playlist, `cover.jpg`, `folder.jpg`, `front.jpg`, `album.jpg`/PNG được gán làm bìa (nếu có). Tệp được đọc trực tiếp từ NAS qua mount rồi chuyển tới trình duyệt hoặc loa qua endpoint có chữ ký.

**Quan trọng:** không nhập IP NAS, `smb://...`, hay mật khẩu NAS vào hộp đường dẫn AURA. Việc mount NAS là tác vụ của Home Assistant OS/Container. Nếu dùng Home Assistant Container, cấu hình mount NAS trên máy host và đưa thư mục đó vào container (read-only nếu được). Kiểm tra nguồn NAS đã hiển thị trong **Media → My media** trước khi thêm vào AURA.

### Đồng bộ và lỗi

- AURA lưu **chỉ metadata** (tên bài, đường dẫn tương đối, dung lượng, thời gian sửa đổi, favorites) trong `.storage`, còn file âm thanh ở nguyên vị trí. Nạp thư viện từ cache khi khởi động, quét trên executor sau khi HA chạy để tránh chặn event loop.
- Mỗi lần quét đối chiếu danh sách đã lưu; thêm/xóa/đổi file sẽ cập nhật thư viện, việc chỉnh sửa file giữ tên và đường dẫn sẽ được phát hiện từ `mtime_ns` và kích thước. File đổi tên được tính là ID khác nên trạng thái yêu thích không được giữ cho file đổi tên.
- Mã lỗi gồm `SOURCE_NOT_FOUND` (NAS chưa mount/thư mục biến mất), `LOCAL_ACCESS_DENIED` (quyền), `LOCAL_IO_ERROR` (lỗi I/O), `LOCAL_PATH_FORBIDDEN` (ngoài thư mục cho phép), `NAS_NOT_MOUNTED` (đường dẫn SMB chưa mount), `SOURCE_TOO_LARGE` (vượt giới hạn). Khi quét lỗi, thư viện cũ không bị xóa.
- Trình phát hỗ trợ `GET`, `HEAD`, HTTP `Range`/`206` và `416` khi phạm vi không hợp lệ. Stream đọc dữ liệu 64 KiB mỗi lần; tệp lớn không được nạp nguyên vào RAM và không được ghi vào ổ đĩa HA. Thực tế định dạng và khả năng seek vẫn phụ thuộc loa (đặc biệt FLAC/OGG trên Cast/TV).
- **Bảo mật:** chỉ đọc thư mục `media_dirs` của Home Assistant và `/media`, chặn đường dẫn thoát thư mục và symlink, chỉ quản trị viên được thêm/sửa/xóa nguồn. URL phát có chữ ký và có thời hạn, nên người có URL còn hạn có thể truy cập nội dung; tránh chia sẻ link đã ký.
- Quét định kỳ 5–1440 phút; dữ liệu NAS **không phải đồng bộ tức thời theo sự kiện filesystem**. Mất kết nối NAS, quá nhiều file hoặc thư mục sẽ có thông báo lỗi. Giới hạn hiện tại 10000 bài và 1000 thư mục cho mỗi nguồn.

**Không phải Plex/Jellyfin/SMB client tích hợp:** phiên bản này không tự kết nối NAS bằng host/port/user/pass và không xử lý/transcode codec cho loa; cần mount nguồn trước. Hình ảnh minh họa được tạo bằng dữ liệu giả, chưa kiểm nghiệm hệ thống NAS và loa thực tế của người dùng.

### Tài liệu Home Assistant

- [Network storage (Home Assistant OS)](https://www.home-assistant.io/common-tasks/os/#network-storage)
- [Local media sources & media_dirs](https://www.home-assistant.io/more-info/local-media/setup-media/)
- [Media source](https://www.home-assistant.io/integrations/media_source/)

## Google Drive: yêu cầu và hạn chế

**Mặc định v0.3.0 không yêu cầu API key.** Chỉ cần tạo thư mục Google Drive chia sẻ `Anyone with the link → Viewer` và dán URL dạng `https://drive.google.com/drive/folders/FOLDER_ID` vào tab **Nguồn nhạc → Thêm**. Tích hợp tự quét trang `https://drive.google.com/embeddedfolderview?id=FOLDER_ID`, đọc tên và ID tệp con, duyệt đệ quy thư mục và tạo playlist. **Không tải bản nhạc về ổ cứng:** trình phát lấy dữ liệu theo luồng từ URL download công khai của Google thông qua relay Home Assistant; có xử lý form xác nhận tải dung lượng lớn ở mức cơ bản.

**Độ tin cậy cần hiểu đúng:** `embeddedfolderview` và trang xác nhận tải không phải API chính thức có cam kết ổn định. Google có thể đổi cấu trúc HTML, trả trang đăng nhập/CAPTCHA, giới hạn lượt tải, không hỗ trợ HTTP Range hoặc ẩn bớt mục khi thư mục rất lớn. Không cam kết hoạt động liên tục với mọi folder / loa Cast / TV; kiểm tra trên nguồn thật. Nếu Google trả lỗi, tích hợp báo mã lỗi, giữ cache danh sách cũ thay vì xóa sạch dữ liệu. Quét HTML lấy ID/tên file/thư mục, thường **không có kích thước/ngày sửa đổi**; thay đổi nội dung của một file mà vẫn giữ nguyên ID/tên có thể không được phát hiện là thay đổi. Không hỗ trợ thư mục riêng tư, shortcut không đọc được hoặc Workspace chặn chia sẻ công khai.

**Chế độ tùy chọn cho người cần ổn định cao hơn:** Có thể mở mục **Nâng cao: Google Drive API key** và điền key Google Cloud đã bật Google Drive API. Khi có key, ứng dụng tiếp tục dùng API chính thức `files.list` và `alt=media` thay cho HTML công khai. Các nguồn v0.2 đã lưu key tiếp tục chạy theo chế độ API; cập nhật link mà không nhập key mới sẽ giữ key cũ. Muốn chuyển nguồn cũ có API key sang chế độ link-only thì xóa nguồn và tạo lại (sẽ tạo ID nguồn mới và có thể mất favorites của nguồn đó).

Tên bài được suy luận từ `Nghệ sĩ - Tên bài.mp3` hoặc tên tệp. Bản thử nghiệm **chưa phân tích ID3/FLAC tags từ byte stream**; cover chỉ lấy từ ảnh nằm cùng folder có tên thông dụng (`cover.jpg`, `folder.jpg`, `front.jpg`, ...). Không lưu ảnh vào ổ đĩa; ảnh được lấy qua signed URL khi giao diện cần.

## OneDrive: yêu cầu và hạn chế

Người dùng phải cung cấp **Microsoft Graph access token** còn hạn, có quyền đọc tệp thích hợp (thường là delegated `Files.Read`) cùng link chia sẻ OneDrive/SharePoint. Graph API `shares/{shareId}/driveItem` và `drives/{driveId}/items/{id}/children` được sử dụng để quét; `/content` để phát trực tuyến. **Bản thử nghiệm chưa có OAuth tự động và refresh token**, nên token hết hạn sẽ phát sinh lỗi `AUTH_DENIED`; cần cập nhật token trong màn hình sửa nguồn. Một số link cá nhân hoặc thư mục chia sẻ của người khác có thể yêu cầu redemption/policy bổ sung và không quét được.

**Không nhập mật khẩu tài khoản Microsoft/Google vào bất kỳ ô nào.** Chỉ sử dụng API key hoặc access token đúng phạm vi; lưu ý các giá trị này được lưu trong `.storage` của Home Assistant (backup storage cần được bảo vệ).

## Phát nhạc, âm lượng, FFT realtime và tải xuống

- Bài nhạc được phát theo đường `Cloud API → Home Assistant (relay RAM 64 KiB) → trình duyệt/loa`, không lưu trọn nhạc vào ổ đĩa. Home Assistant vẫn phải nhận và chuyển tiếp toàn bộ lưu lượng mạng, vì vậy cần băng thông và đường kết nối đủ tốt.
- Loa Cast/DLNA/TV phải **truy cập được URL HA** được cấu hình; nếu HA chỉ truy cập qua HTTPS với certificate không được loa tin cậy, một số thiết bị có thể không phát. Codec và Range phải được thiết bị/provider hỗ trợ.
- **EQ, preamp, compressor, balance và tốc độ 0.5–2× chỉ tác động đến phát âm thanh trong trình duyệt.** 10 chế độ visualizer dùng FFT âm thanh giải mã thật trong trình duyệt. Với Cast/DLNA/TV, thẻ mở một **luồng nhạc phân tích song song, không phát tiếng** để vẽ FFT; đây là âm thanh stream cùng nguồn, **không phải tín hiệu đo tại loa**, nên có thể trễ hoặc lệch nhịp khi mạng/loa buffer khác nhau. Browser cần hỗ trợ codec và không chặn autoplay; khi không truy cập/giải mã được thì visualizer không hiện sóng giả. Luồng phân tích tiêu tốn thêm băng thông so với chỉ phát trên loa. Để áp EQ thật lên Cast/DLNA/TV cần pipeline transcode/DSP phía HA (chưa có).
- Remote playback: next/previous, pause/resume/stop, seek/volume/mute được điều phối qua phiên phát Home Assistant đến tất cả loa đang chọn. Máy chủ giữ hàng đợi để bấm next/previous từ mọi màn hình, còn khả năng auto-next khi loa ngoài phát hết bài phụ thuộc thiết bị và **chưa được bảo đảm**; một số TV không hỗ trợ mọi lệnh. Trình duyệt gửi sự kiện kết thúc bài một lần theo ID để tránh nhiều màn hình cùng nhảy bài.
- Khi phát trên **các trình duyệt khác nhau**, trạng thái và điểm tua được đồng bộ tương đối. Các trình duyệt phải có quyền phát âm thanh riêng (autoplay policy), và đường truyền/đệm giải mã có thể tạo chênh lệch thời gian; đây **không phải multiroom audio bit-perfect**. Không bật EQ Web Audio lên loa Cast/DLNA.
- Khi chọn nhiều loa mà không dùng `media_player.join`, các lệnh được gửi song song, nhưng **không có đồng hồ âm thanh chung**, nên có thể lệch tiếng. Chế độ join chỉ hoạt động với hệ thống hỗ trợ nhóm như hướng dẫn [Home Assistant join](https://www.home-assistant.io/actions/media_player.join/). Nếu một loa không nhận lệnh, cảnh báo hiển thị rõ; các loa thành công vẫn được đánh dấu đang hoạt động.
- Lời nhạc LRC, metadata ID3 chuyên sâu, OAuth renew, phát đa loa đồng bộ chính xác giữa các hãng, cache cover on-disk, WebDAV/S3, SMB/NFS trực tiếp chưa mount, resume tại thời điểm cũ và gapless chưa được triển khai.

## Marketplace (Home Assistant 2026.11+)

Home Assistant **Marketplace** thay thế HACS từ 2026.11 (Home Assistant mới nhất khi biên soạn là 2026.12), vẫn sử dụng `hacs.json` và cấu trúc `custom_components/` như dự án này. Để cài qua **Settings → Marketplace → Add from link**, trước hết cần tạo **GitHub repository công khai**, đưa nội dung thư mục này lên, điền URL thật vào `manifest.json` (`documentation`, `issue_tracker`) và phát hành/tối ưu thêm. File ZIP gửi kèm **chưa phải một repository Marketplace đã được xuất bản**.

## Gỡ lỗi

Vào **Settings → System → Logs** hoặc thêm đoạn sau vào `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.media_player_cloud: debug
```

Các lỗi được phản ánh ở tab *Nguồn nhạc* theo mã, số lượng bài, thời điểm quét và số bài thay đổi. Khi Google Drive không key báo `PUBLIC_FOLDER_PRIVATE` / `PUBLIC_FOLDER_FORMAT`, kiểm tra chia sẻ Anyone with the link, xác nhận trang có thể mở từ chế độ ẩn danh và khả năng Google đã thay đổi HTML. Nếu dùng API key mà gặp 403, kiểm tra quyền và key. Khi OneDrive báo 401/403, kiểm tra token, quyền Graph và chính sách chia sẻ. Khi loa báo `SPEAKER_PLAY_FAILED`, kiểm tra URL HA, giao thức, codec, khả năng hỗ trợ byte ranges của loa.

## Tài liệu tham khảo chính thức

- [Google Drive API — Search for files and folders](https://developers.google.com/workspace/drive/api/guides/search-files) (chế độ key)
- [gdown — anonymous public folder listing](https://github.com/wkentaro/gdown/blob/main/gdown/download_folder.py) (tham khảo cách đọc trang công khai không key)
- [Microsoft Graph — Access shared items](https://learn.microsoft.com/en-us/graph/api/shares-get?view=graph-rest-1.0)
- [Microsoft Graph — List children](https://learn.microsoft.com/en-us/graph/api/driveitem-list-children?view=graph-rest-1.0)
- [Home Assistant — Google Cast](https://www.home-assistant.io/integrations/cast)
- [Home Assistant — Register frontend resources](https://contributors.home-assistant.io/frontend/custom-ui/resources/)
- [Home Assistant — Marketplace](https://www.home-assistant.io/integrations/marketplace)

## Giao diện gốc và kiểm thử

- `design/AURA_Player_HTML_goc.html`: bản HTML AURA độc lập do người dùng cung cấp, để đối chiếu thiết kế; đây **không phải** file cần nhúng vào Home Assistant.
- `preview.html`: bản xem thử giao diện với dữ liệu giả lập, **không kết nối nguồn cloud thật**.
- `TESTING.md`: danh mục kiểm thử HA, Google Drive, OneDrive, Cast/DLNA và các giới hạn cần xác minh khi triển khai thật.

## Bản quyền

Dự án phát triển mới dựa trên layout HTML do người dùng gửi, không chèn nguồn nhạc có bản quyền. Người dùng tự chịu trách nhiệm về quyền truy cập và phát nội dung cloud.


## Kiểm thử mã v0.8.0

Chạy từ thư mục dự án:

```bash
python -m unittest discover -s tests -p 'test_*.py' -q
python tests/check_frontend_ui.py
python tests/check_local_ui.py
python tests/check_audio_volume_download_ui.py
node --check custom_components/media_player_cloud/frontend/aura-player-card.js
python tests/check_theme_ui.py
```

**66 unit test đạt** tại thời điểm đóng gói. Chromium kiểm tra FFT bằng tệp WAV 440 Hz giải mã thật, âm lượng trên trình duyệt và hai loa giả, trạng thái mute, nút tải và danh sách cuộn. Các kiểm thử trên dùng mock Home Assistant và file âm thanh nội bộ; chúng **không chứng minh** khả năng phát/đo FFT chính xác trên mọi thiết bị Cast/DLNA/TV hoặc nguồn cloud thực tế. Nếu loa không hỗ trợ `volume_set`/`volume_mute`, người dùng sẽ thấy lỗi cụ thể và cần dùng điều khiển âm lượng riêng của thiết bị.
