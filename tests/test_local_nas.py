"""Read-only Home Assistant media & mounted NAS scanner tests."""
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import tempfile
import types
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'custom_components' / 'media_player_cloud'
PKG = 'local_media_tests'
package = types.ModuleType(PKG)
package.__path__ = [str(ROOT)]
sys.modules[PKG] = package
for name in ('const', 'sources', 'local_sources'):
    spec = importlib.util.spec_from_file_location(f'{PKG}.{name}', ROOT / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
local = sys.modules[f'{PKG}.local_sources']
SourceError = sys.modules[f'{PKG}.sources'].SourceError


class LocalSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.media = Path(self.temp.name) / 'media'
        self.media.mkdir()
        self.nas = self.media / 'NAS_Music'
        self.nas.mkdir()
        self.allowed = [{'path': str(self.media), 'label': 'Media'}]
        (self.nas / 'Artist - First.mp3').write_bytes(b'0123456789')
        (self.nas / 'folder.jpg').write_bytes(b'JPG')
        (self.nas / 'Jazz').mkdir()
        (self.nas / 'Jazz' / 'Second.FLAC').write_bytes(b'flac-payload')
        (self.nas / 'Jazz' / 'front.png').write_bytes(b'PNG')
        (self.nas / 'README.txt').write_text('ignore')
        self.source = {'id': 'src', 'kind': 'nas', 'url': str(self.nas)}

    def test_validate_allowed_source_and_normalized_path(self):
        info = local.validate_local_source(str(self.nas) + '/Jazz/../', self.allowed)
        self.assertEqual(info['local_path'], str(self.nas))

    def test_forbidden_config_private_and_relative_path(self):
        for bad in (self.temp.name, str(self.media / '..' / 'private'), '/etc', '/config/.storage', 'music', 'smb://10.0.0.10/music'):
            with self.subTest(bad=bad), self.assertRaises(SourceError):
                local.validate_local_source(bad, self.allowed)

    def test_scan_folder_playlist_cover_and_metadata(self):
        tracks = local.scan_local_source(self.source, self.allowed)
        self.assertEqual(len(tracks), 2)
        self.assertEqual([t['folder'] for t in tracks], ['', 'Jazz'])
        self.assertEqual(tracks[0]['title'], 'First')
        self.assertEqual(tracks[0]['artist'], 'Artist')
        self.assertEqual(tracks[0]['cover_id'], 'folder.jpg')
        self.assertEqual(tracks[1]['cover_id'], 'Jazz/front.png')
        self.assertEqual(tracks[0]['size'], 10)
        self.assertTrue(tracks[0]['modified'].isdigit())
        self.assertEqual(tracks, local.scan_local_source(self.source, self.allowed))

    def test_symlink_files_and_directories_are_never_scanned(self):
        external = Path(self.temp.name) / 'secret.mp3'
        external.write_bytes(b'secret')
        (self.nas / 'link.mp3').symlink_to(external)
        (self.nas / 'link_folder').symlink_to(external.parent, target_is_directory=True)
        tracks = local.scan_local_source(self.source, self.allowed)
        self.assertEqual(len(tracks), 2)
        with self.assertRaises(SourceError):
            local.open_media_file(self.source, 'link.mp3', self.allowed)
        with self.assertRaises(SourceError):
            local.open_media_file(self.source, 'link_folder/secret.mp3', self.allowed)

    def test_directory_escape_and_non_music_are_forbidden(self):
        for bad in ('../secret.mp3', '/etc/passwd', 'Jazz/../../private.mp3', 'README.txt', 'Jazz\\Second.FLAC'):
            with self.subTest(bad=bad), self.assertRaises(SourceError):
                local.open_media_file(self.source, bad, self.allowed)

    def test_range_ready_fd_and_cover(self):
        fd = local.open_media_file(self.source, 'Artist - First.mp3', self.allowed)
        try:
            self.assertEqual(os.pread(fd, 4, 3), b'3456')
            self.assertEqual(os.fstat(fd).st_size, 10)
        finally:
            os.close(fd)
        fd = local.open_media_file(self.source, 'Jazz/front.png', self.allowed, True)
        try:
            self.assertEqual(os.pread(fd, 5, 0), b'PNG')
        finally:
            os.close(fd)

    def test_deleted_file_reports_specific_error(self):
        (self.nas / 'Artist - First.mp3').unlink()
        with self.assertRaises(SourceError) as error:
            local.open_media_file(self.source, 'Artist - First.mp3', self.allowed)
        self.assertEqual(error.exception.code, 'FILE_NOT_FOUND')

    def test_disconnected_mount_retains_error(self):
        shutil.rmtree(self.nas)
        with self.assertRaises(SourceError) as error:
            local.scan_local_source(self.source, self.allowed)
        self.assertEqual(error.exception.code, 'SOURCE_NOT_FOUND')

    def test_root_whitelist_from_hass_config(self):
        class Config:
            media_dirs = {'my_music': self.nas}
        class FakeHass:
            config = Config()
        roots = local.configured_media_roots(FakeHass())
        self.assertTrue(any(r['path'] == str(self.nas) for r in roots))
        self.assertTrue(any(r['path'] == '/media' for r in roots))

    def test_external_symlink_source_rejected(self):
        outside = Path(self.temp.name) / 'outside'
        outside.mkdir()
        (self.media / 'symlink').symlink_to(outside, target_is_directory=True)
        with self.assertRaises(SourceError) as error:
            local.validate_local_source(str(self.media / 'symlink'), self.allowed)
        self.assertEqual(error.exception.code, 'LOCAL_PATH_FORBIDDEN')

    def test_rename_or_update_detectable_from_scan(self):
        before = local.scan_local_source(self.source, self.allowed)
        a = self.nas / 'Artist - First.mp3'
        a.write_bytes(b'longer-payload-data')
        after = local.scan_local_source(self.source, self.allowed)
        self.assertEqual(before[0]['id'], after[0]['id'])
        self.assertNotEqual(before[0]['size'], after[0]['size'])
        a.rename(self.nas / 'Artist - New.mp3')
        after_rename = local.scan_local_source(self.source, self.allowed)
        self.assertNotEqual(after[0]['id'], after_rename[0]['id'])


if __name__ == '__main__':
    unittest.main()

# Verify that the full HTTP handler serves byte ranges, including suffix ranges,
# without ever copying the entire file into memory.
import asyncio
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
for _name in ('homeassistant', 'homeassistant.components', 'homeassistant.components.http'):
    if _name not in sys.modules:
        sys.modules[_name] = types.ModuleType(_name)
sys.modules['homeassistant.components.http'].HomeAssistantView = type('HomeAssistantView', (), {})
spec = importlib.util.spec_from_file_location(f'{PKG}.http', ROOT / 'http.py')
local_http = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = local_http
spec.loader.exec_module(local_http)


class LocalHttpTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.media = Path(self.dir.name) / 'media'
        self.media.mkdir()
        self.audio = self.media / 'Track.mp3'
        self.audio.write_bytes(b'0123456789')
        self.cover = self.media / 'cover.jpg'
        self.cover.write_bytes(b'COVER')
        self.source = {'id': 'src', 'kind': 'local', 'url': str(self.media)}
        self.track = {'mime': 'audio/mpeg', 'cover_mime': 'image/jpeg'}

        class MockHass:
            async def async_add_executor_job(self, fn, *args):
                return await asyncio.to_thread(fn, *args)

        class MockManager:
            hass = MockHass()
            media_roots = [{'label': 'test', 'path': str(self.media)}]

        self.manager = MockManager()
        app = web.Application()
        view = local_http.CloudStreamView()

        async def handler(request):
            kind = request.match_info['kind']
            return await view._serve_local(request, self.manager, self.source, self.track,
                                           kind, 'cover.jpg' if kind == 'cover' else 'Track.mp3',
                                           request.method == 'HEAD')
        app.router.add_route('*', '/file/{kind}', handler)
        self.server = TestServer(app)
        self.client = TestClient(self.server)
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()
        self.dir.cleanup()

    async def test_full_and_range_streaming(self):
        async with self.client.get('/file/stream') as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(await resp.read(), b'0123456789')
            self.assertEqual(resp.headers['Accept-Ranges'], 'bytes')
        async with self.client.get('/file/stream', headers={'Range': 'bytes=3-6'}) as resp:
            self.assertEqual(resp.status, 206)
            self.assertEqual(resp.headers['Content-Range'], 'bytes 3-6/10')
            self.assertEqual(await resp.read(), b'3456')
        async with self.client.get('/file/stream', headers={'Range': 'bytes=-3'}) as resp:
            self.assertEqual(resp.status, 206)
            self.assertEqual(await resp.read(), b'789')

    async def test_download_attachment_and_range(self):
        self.track["name"] = "Nhạc Thử - Bản Chuẩn.mp3"
        async with self.client.get('/file/download') as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(await resp.read(), b'0123456789')
            disposition = resp.headers.get('Content-Disposition', '')
            self.assertTrue(disposition.startswith('attachment;'), disposition)
            self.assertIn("filename*=UTF-8''", disposition)
            self.assertEqual(resp.headers['Content-Length'], '10')
        async with self.client.get('/file/download', headers={'Range': 'bytes=2-5'}) as resp:
            self.assertEqual(resp.status, 206)
            self.assertEqual(resp.headers['Content-Range'], 'bytes 2-5/10')
            self.assertEqual(await resp.read(), b'2345')
            self.assertIn('attachment;', resp.headers['Content-Disposition'])
        async with self.client.head('/file/download') as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn('attachment;', resp.headers['Content-Disposition'])

    async def test_head_cover_and_unsatisfiable(self):
        async with self.client.head('/file/stream') as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers['Content-Length'], '10')
        async with self.client.get('/file/cover') as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(await resp.read(), b'COVER')
        async with self.client.get('/file/stream', headers={'Range': 'bytes=90-'}) as resp:
            self.assertEqual(resp.status, 416)
            self.assertEqual(resp.headers['Content-Range'], 'bytes */10')
