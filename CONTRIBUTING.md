# Contributing / Đóng góp

Please open an issue before changing architecture. Include Home Assistant release, selected source type, speaker entities/capabilities, screenshots with sensitive data removed, and reproducible steps. Use focused PRs, run the included tests and keep Vietnamese/English docs consistent.

Vui lòng tạo issue trước khi thay đổi kiến trúc. Cung cấp phiên bản HA, loại nguồn nhạc, thiết bị phát, bước tái hiện lỗi và log đã xóa token/password. Chạy lại unit tests, kiểm tra responsive và cập nhật đồng thời README Việt/Anh.

## Local checks

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q tests
python -m compileall -q custom_components/media_player_cloud
node --check custom_components/media_player_cloud/frontend/aura-player-card.js
```

Never commit music, album art you do not own, user credentials or Home Assistant `.storage`.
