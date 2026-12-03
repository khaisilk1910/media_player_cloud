# Security Policy / Chính sách bảo mật

## Private disclosure / Báo lỗi riêng tư

Please do **not** disclose access tokens, API keys, NAS credentials, live signed URLs or Home Assistant public addresses in GitHub issues. For suspected security vulnerabilities use GitHub **Security → Advisories → Report a vulnerability** where enabled, or contact the repository maintainer through a private channel shown on their GitHub profile. Do not publish exploit details before a fix is available.

Không đăng token, API key, mật khẩu NAS, link stream còn hiệu lực hoặc địa chỉ HA nhạy cảm vào issue công khai. Dùng GitHub **Security → Report a vulnerability** (nếu có) hoặc kênh riêng của người duy trì.

## Scope

- Source URLs are considered untrusted. Local paths should stay inside configured HA Media folders and must not escape through traversal or symlinks.
- Stream endpoints have expiring signatures, but **a leaked signed URL may be used until expiry**; never post it publicly.
- Users are responsible for securing HTTPS/network access, backups and third-party provider permissions.
- This beta has synthetic unit tests but has not undergone an external security audit.
