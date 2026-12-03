## v0.10.0 — Playback-first default cover QA

- Run `python tests/check_default_cover_ui.py` with Playwright/Chromium installed. This browser test injects bundled WebP assets as data URLs because the test environment restricts HTTP; the integration serves them from a Home Assistant static path.
- Verify that the Play command completes while external artwork decoding is intentionally delayed. Local cover should appear immediately. Confirm the vinyl cover stays sharp, center spindle is visible, and only the backdrop is blurred.
- Test verified online art replacement, invalid-image fallback, rejection of stale results from the previous song, and responsive widths 280, 370, 500, 760, 1200 px.
- Run `python -m pytest -q` to check matching strictness, unknown-artist fallback, all six lightweight WebP assets, and earlier functionality.
- On a real Home Assistant installation, verify actual MP3/FLAC tags, folder.jpg, unknown artists, no-network operation and a confident MusicBrainz match. Confirm audio starts normally while artwork lookup fails or times out.

# v0.6.0: Themes, lựa chọn mặc định và độ tương phản

- [ ] Mở dashboard và bấm nút **Bảng màu** ở góc phải, thấy đúng 6 theme: Gold gốc + 5 theme mới.
- [ ] Chọn từng theme; màu nền, panel, text, nút Play, thanh âm lượng, EQ, modal, slider, FFT canvas cùng thay đổi; chữ luôn có độ tương phản đủ tốt, đặc biệt Pearl Studio.
- [ ] Khi đang phát nhạc, đổi theme không dừng/tải lại bài, không mất seek/volume/trạng thái loa và không gọi lại WebSocket chỉ vì đổi màu.
- [ ] Tải lại trang: giữ theme người dùng đã chọn trên cùng trình duyệt. Mở thêm thẻ cùng entry_id trong cùng trình duyệt: màu thay đổi theo nhau, không ảnh hưởng đồng bộ playback HA.
- [ ] Mở card editor, chỉnh `theme: sapphire`/`theme: pearl`; mặc định được lưu trong cấu hình dashboard. Máy/trình duyệt chưa có sở thích riêng nhận theme mặc định.
- [ ] Mở trên điện thoại 360–430px, bộ chọn màu nằm trọn trong viewport; bảng nguồn/bài hát vẫn cuộn độc lập. Trên `prefers-reduced-motion`, không có chuyển động đột ngột.
- [ ] Chạy `node --check custom_components/media_player_cloud/frontend/aura-player-card.js` và `python tests/check_theme_ui.py` (Chromium/Playwright), cùng 54 unit tests backend.

**Lưu ý:** Các thử nghiệm tự động dùng dữ liệu giả lập; không thay thế xác nhận thực tế trên Home Assistant/loa của bạn.

---

# v0.5.0: Kiểm thử âm lượng, FFT realtime, tải nhạc và entity chuẩn

- [ ] Kéo âm lượng 10%, 37%, 100% khi phát trong trình duyệt: nghe mức thay đổi và thấy thanh số phần trăm phản hồi; thử mute/unmute và mở hai dashboard để kiểm tra đồng bộ.
- [ ] Chọn loa Cast/DLNA/TV nhưng **chưa nhấn Play**, kéo âm lượng: thiết bị hỗ trợ `media_player.volume_set` phải nhận `volume_level` trong miền 0–1. Chọn 2 loa và kiểm tra cả hai; khi 1 loa không hỗ trợ phải hiển thị lỗi theo entity.
- [ ] Phát MP3/WAV thật từ HA/NAS/cloud trên trình duyệt: cả 10 mode FFT phải biến đổi theo âm nhạc; pause/stop phải không vẽ tín hiệu giả.
- [ ] Chuyển sang loa: trình duyệt có thể tự mở silent monitor; nếu bị chặn autoplay, nhấn **Bật sóng realtime**. Xác nhận FFT có dữ liệu audio khi nguồn và browser hỗ trợ codec; kiểm tra tần số dữ liệu trùng nguồn nhưng độ trễ so với loa có thể khác do buffering.
- [ ] Dùng điện thoại ở chế độ ẩn dashboard: monitor phải tạm dừng để tránh tải luồng không cần thiết. Tắt kết nối media/codec không hỗ trợ: cảnh báo không có FFT thật, không mô phỏng.
- [ ] Bấm **⤓ tải bài** cạnh **♥**; kiểm tra tên file tải, HTTP `Content-Disposition: attachment`, `Range` trả 206, URL ký hết hạn 10 phút. Tải từ NAS và các nguồn cloud, không phát bài khi bấm nút.
- [ ] Dùng entity AURA trong bảng điều khiển Home Assistant chuẩn và **Media Browser**: thấy nguồn/thư mục con/bài, play/pause/stop/seek/next/previous, shuffle, repeat, volume và mute. Thử thư viện lớn và quyền nguồn.
- [ ] Tải bản v0.5.0, hard-refresh Lovelace resource `?v=0.5.0` và kiểm tra startup HA không có lỗi import `voluptuous` và không bị chậm bởi quét thư mục mạng.
- [ ] Chạy 54 unit tests và kiểm thử Playwright (`tests/check_audio_volume_download_ui.py`, `tests/check_frontend_ui.py`, `tests/check_local_ui.py`). Các bài thử giả lập không thay thế kiểm tra trên Home Assistant và loa thật.

---

# v0.4.0: Home Assistant local/NAS checklist

- [ ] Home Assistant OS: mount NAS SMB/NFS using Settings → System → Storage, Usage=Media; confirm `/media/<name>` and Media → My media.
- [ ] Home Assistant Container: bind-mount media volume read-only into container; confirm path is visible inside container.
- [ ] Add a local `/media/music` source and an NAS source, then confirm tracks, subfolders as playlists and `cover.jpg` art.
- [ ] Add/remove/rename a song; rescan, check diffs and favorites. Update existing bytes; check size/mtime update.
- [ ] Unmount NAS/disconnect network; rescan should return specific error and preserve cached tracks; restore mount and scan again.
- [ ] Test MP3/FLAC range seek and artwork in browser, on Cast, DLNA and TV, including 206 responses and 416 invalid ranges.
- [ ] Attempt path `/config/.storage`, `../`, symlinks, and `smb://`; reject safely.
- [ ] Verify new source form contains a media root selector and hides Google/Graph credentials when local/NAS selected.
- [ ] Check dashboard source list and 120+ songs remain scrollable; multi-device/multi-speaker controls still synchronize.
- [ ] Reboot Home Assistant; cache should load without waiting for NAS.

Not yet validated in a real Home Assistant/NAS network. Existing browser and unit tests are simulated.

---

# Kiểm thử triển khai Media Player Cloud

Đây là checklist cần chạy trực tiếp trên Home Assistant 2026.12 trước khi dùng lâu dài. Bộ thử tự động hiện gồm 54 unit tests quét cloud/NAS và phiên phát/đa loa bằng giả lập, cùng browser smoke test cho WebSocket đồng bộ hai thẻ, nhiều loa, vùng cuộn, cú pháp Python/JavaScript và giao diện Chromium; chưa chứng minh phát cloud thật với mọi loa.

1. Khởi động HA với tích hợp nhưng chưa tạo nguồn: kiểm tra HA hoàn tất startup bình thường; entity `media_player` tồn tại; không gọi API cloud đồng bộ trong giai đoạn khởi động.
2. Với dashboard Lovelace chế độ storage, thêm card từ card picker; kiểm tra trong Settings > Dashboards > Resources chỉ có một URL AURA và các resource cũ không mất.
3. Thêm Google Drive public chỉ với link, không có API key; kiểm tra hiển thị tên folder, thư mục con, số bài hát, và cover.jpg/folder.png.
4. Nhấn chơi trong trình duyệt, seek, tua, pause, next; theo dõi DevTools Network rằng `/api/media_player_cloud/stream/` trả 200 hoặc 206 và không có file âm thanh mới trên đĩa HA.
5. Thử 5-band EQ, preamp, balance, compressor với trình duyệt có Web Audio API; xác nhận tác dụng **chỉ trong trình duyệt**.
6. Chọn loa Cast, DLNA và TV khác nhau đã tích hợp với HA; xác minh loa truy cập được base URL HA; thử play/pause/next/volume. Thử MP3 trước vì FLAC/OGG phụ thuộc codec thiết bị.
7. Thêm/xóa/đổi tên một bài trong cloud; bấm quét lại và xác minh chỉ mục có thay đổi, favorite còn nguyên khi bài vẫn tồn tại.
8. Tắt mạng hoặc thu hồi chia sẻ; sau lần quét, source có `error_code` và thông báo, dữ liệu bài cũ còn nguyên; khôi phục rồi quét lại.
9. Dùng OneDrive Graph token hợp lệ, sau đó thử token sai/hết hạn: lỗi phải được báo rõ. Bản v0.2.0 vẫn chưa tự làm mới token.
10. Kiểm tra màn hình điện thoại dưới 430px, tablet và desktop; mở modal thêm nguồn, chuyển tab và bộ chọn loa.
11. Kiểm tra nhật ký `custom_components.media_player_cloud: debug` không chứa API key/access token và không lộ dữ liệu quyền riêng tư trong lời báo lỗi.

## Những tính năng chưa có

OAuth tự đăng nhập và refresh token, transcode/EQ cho Cast/DLNA, LRC synchronized lyrics, ID3/FLAC metadata và embedded cover, playlist remote auto-next tự động đáng tin cậy, tự kiểm tra thiết bị thật; cần triển khai thêm nếu sử dụng bản production.

## Kiểm thử v0.2.0: đồng bộ nhiều thiết bị và đa loa

12. Mở cùng dashboard ở máy tính và điện thoại. Bấm phát, tạm dừng, tiếp tục, dừng, next/previous, shuffle, repeat tại một máy; màn hình còn lại phải nhận cập nhật qua WebSocket gần như tức thời, không chờ 30 giây.
13. Chọn **Trình duyệt** và phát từ một thiết bị; mở trình duyệt mới, xác minh bài và vị trí phát khớp tương đối. Khi trình duyệt chặn autoplay, phải hiện **Bật âm thanh trên thiết bị này**, nhấn để cho phép nghe cục bộ. Kiểm tra không có 2 lần nhảy bài khi cùng nghe trên nhiều trình duyệt.
14. Chọn 2 loa hỗ trợ play_media, không bật nhóm: play/pause/resume/stop/seek/volume đồng thời; kiểm tra log cụ thể khi một loa không phát được. Không đánh giá phát đồng pha ở chế độ này.
15. Chọn loa thuộc cùng hệ sinh thái có GROUPING, bật nhóm. Xác nhận `media_player.join` thành công và có chơi đồng bộ; chuyển về trình duyệt/loa khác phải gọi unjoin. Thử loa không hỗ trợ và xác nhận lỗi `GROUPING_FAILED` hoặc `GROUP_UNJOIN_FAILED` có giải thích.
16. Nhập thư viện nhiều trăm bài và nhiều chục nguồn, kiểm tra danh sách cuộn trong sidebar, không kéo dài toàn thẻ. Lặp lại ở màn hình 430 px và desktop 1365 px.
17. Chạy `python -m unittest discover -s tests -p 'test_*.py' -v` và `python tests/check_frontend_ui.py` (requires Playwright/Chromium). Các test giả lập **không** thay thế kiểm chứng trên các loa thật.

## Kiểm thử bổ sung v0.3.0: Google Drive chỉ dùng link public

18. Tạo thư mục chia sẻ `Anyone with the link → Viewer`, có ít nhất một MP3, thư mục con, `cover.jpg`; thêm link **không nhập API key**. Đợi scan, kiểm tra đúng bài, đường dẫn playlist và ảnh cover.
19. Phát MP3 thực tế trên trình duyệt, kiểm tra Network: endpoint stream trả byte âm thanh (`audio/mpeg` hoặc octet-stream), **không** trả HTML trang xác nhận. Kiểm tra seek bằng Range; một số public download endpoint của Google có thể bỏ qua Range và loa sẽ không tua được.
20. Kiểm tra file dung lượng lớn có màn hình xác nhận tải và tài khoản Google đặt giới hạn tải. Khi lỗi phải báo rõ, không ghi bài hát xuống đĩa. Kiểm tra riêng với Cast/DLNA.
21. Bỏ quyền chia sẻ công khai, đổi cấu trúc trang trả về (HTML lạ), thử link xóa và nguồn công khai nhưng folder con riêng tư: quét phải báo lỗi và giữ dữ liệu cache cũ.
22. Thử thư mục lớn hàng trăm/nghìn file: xác minh Google `embeddedfolderview` thực sự trả đủ bài. Nếu thiếu bài mà không có mã lỗi, sử dụng chế độ API key chính thức; parser HTML công khai không bảo đảm tính đầy đủ.
23. Thử nguồn v0.2 có API key: nâng cấp lên v0.3 không mất dữ liệu, quét vẫn đi theo API chính thức.

**Lưu ý:** Những kiểm tra trên là checklist cần thực hiện trên Google Drive/Home Assistant thực tế. Chưa có thử nghiệm kết nối trực tiếp với Google hoặc loa thật trong môi trường phát triển này.


## Responsive v0.7.0: thu/phóng kích thước thẻ

Tự động: `python tests/check_responsive_v070.py`, với Chromium/Playwright và file `preview.html`. Kiểm thử card có kích thước 280, 310, 345, 370, 425, 500, 540, 640, 760, 920, 960, 1080, 1200px trong cửa sổ trình duyệt 1500px. Xác nhận đĩa vinyl nằm trong panel, không giao nhau với sidebar, danh sách vẫn cuộn, các popup không ra ngoài thẻ, 6 theme đổi bình thường và `<audio>` không bị dựng lại.

Kiểm tra thực tế Home Assistant: đặt thẻ tại Lovelace Sections 9–12 columns; kéo từ một cột hẹp sang cột rộng; thử cùng dashboard trên điện thoại 320/375/430px và tablet 768px; thử trong Masonry, Grid Card, Vertical Stack; chọn nguồn, chuyển tab EQ, đổi theme, dùng nút yêu thích/tải nhạc, kéo âm lượng và phát nhạc khi thay đổi chiều rộng. Thẻ phải chuyển hai cột → dọc ngay khi co hẹp, không cần tải lại dashboard. Với hàng ngàn bài, vùng danh sách vẫn có thanh cuộn nội bộ. Nếu Dashboard dùng chiều cao cố định, chọn *Fit height to content* để tránh Dashboard tự cắt phần dưới của thẻ.


## Artwork v0.8.0: cover nguồn, tìm kiếm web, nền mờ và đĩa than

Chạy kiểm thử tự động:

```sh
cd media_player_cloud
PYTHONPATH=tests pytest -q
python tests/check_cover_ui_v080.py
python tests/check_responsive_v070.py
python tests/check_audio_volume_download_ui.py
python tests/check_theme_ui.py
```

Kết quả kiểm thử giả lập: **66 unit tests đạt**, gồm ID3 APIC, FLAC PICTURE, cover ưu tiên theo tên bài, tra cứu album với tên/nghệ sĩ khớp, từ chối redirect khác miền, giới hạn ảnh, cache HMAC/HEAD, invalidation khi file đổi, và luồng cập nhật từ WebSocket. Chromium đạt khi ảnh thực decode thành công, nền `blur(30px)`, nhãn đĩa `filter:none`, lỗ tâm đúng giữa, chuyển bài xoá ảnh cũ, cập nhật cover khi vẫn cùng bài và co giãn 280/370/500/760/1200px.

Kiểm tra thủ công trên HA/NAS thực: tạo MP3 chứa APIC, FLAC chứa PICTURE, ảnh `Tên bài.jpg`, ảnh `folder.jpg`; xác nhận độ ưu tiên và nền/đĩa hiển thị. Thử Google Drive/OneDrive có cover nằm cạnh bài; thử bài không có ảnh, nghệ sĩ nhận dạng được trong MusicBrainz/Cover Art Archive, theo dõi log. Thử tên bài trùng nhau khác ca sĩ (không lấy sai ảnh), internet bị ngắt (nhạc vẫn phát), chuyển liên tục giữa các bài, mở nhiều bảng điều khiển, và nguồn mới được quét lại.

**Chưa kiểm chứng trực tiếp trên Home Assistant/NAS hoặc MusicBrainz thực** trong môi trường phát triển: cần thử nghiệm trước khi sử dụng production, đặc biệt trên file M4A và các nguồn thiếu tên nghệ sĩ.
