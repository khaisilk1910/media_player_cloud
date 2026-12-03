"""Anonymous Google Drive scanner and streaming helpers; no external cloud calls."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest

BASE = Path(__file__).resolve().parents[1] / 'custom_components' / 'media_player_cloud'
PKG = 'public_drive_tests'
package = types.ModuleType(PKG)
package.__path__ = [str(BASE)]
sys.modules[PKG] = package
for name in ('const', 'sources'):
    spec = importlib.util.spec_from_file_location(f'{PKG}.{name}', BASE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
sources = sys.modules[f'{PKG}.sources']

FID = '1' + 'A' * 26
FOLDER = '1' + 'B' * 26
CID = '1' + 'C' * 26
COVER = '1' + 'D' * 26

def html_body(anchors, title='Public Music'):
    return '<html><head><title>'+title+'</title></head><body><div id="folder-view">' + anchors + '</div></body></html>'

class FakeStream:
    def __init__(self, data):
        self.data = data
    async def read(self, amount):
        return self.data[:amount]

class FakeResponse:
    def __init__(self, status, body, content_type='text/html; charset=utf-8'):
        self.status = status
        self.headers = {'Content-Type': content_type}
        self.content = FakeStream(body.encode() if isinstance(body, str) else body)
        self.content_length = len(self.content.data)
    async def __aenter__(self): return self
    async def __aexit__(self, *args): return False

class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.responses.pop(0)

class ParserTests(unittest.TestCase):
    def test_url_requires_only_public_link(self):
        parsed = sources.validate_source('google_drive', 'https://drive.google.com/drive/folders/'+FID)
        self.assertEqual(parsed['folder_id'], FID)
    def test_parse_file_folder_cover_and_unicode(self):
        page = html_body(f'<a href="https://drive.google.com/file/d/{FID}/view">Nghệ sĩ - Bài hát.mp3</a>'
                         f'<a href="https://drive.google.com/drive/folders/{FOLDER}">Tuyển tập</a>'
                         f'<a href="https://drive.google.com/file/d/{COVER}/view">cover.jpg</a>')
        name, children = sources.parse_public_folder_html(page)
        self.assertEqual(name, 'Public Music')
        self.assertEqual([x['name'] for x in children], ['Nghệ sĩ - Bài hát.mp3', 'Tuyển tập', 'cover.jpg'])
        self.assertEqual(children[1]['mimeType'], 'application/vnd.google-apps.folder')
        self.assertEqual(children[0]['mimeType'], 'audio/mpeg')
    def test_unrelated_host_filtered(self):
        name, items = sources.parse_public_folder_html(html_body(f'<a href="https://drive.google.com.evil.test/file/d/{FID}/view">evil.mp3</a>'))
        self.assertEqual(items, [])
    def test_login_html_raises(self):
        with self.assertRaises(sources.SourceError) as ex:
            sources.parse_public_folder_html('<title>Sign in</title><a href="https://accounts.google.com">Sign in</a>')
        self.assertIn(ex.exception.code, ('PUBLIC_FOLDER_UNAVAILABLE', 'PUBLIC_FOLDER_FORMAT'))

class ScanTests(unittest.IsolatedAsyncioTestCase):
    async def test_recursive_folder_no_key_no_file_download(self):
        root = html_body(f'<a href="https://drive.google.com/file/d/{FID}/view">Ca sĩ - Một.mp3</a>'
                         f'<a href="https://drive.google.com/file/d/{COVER}/view">cover.jpg</a>'
                         f'<a href="https://drive.google.com/drive/folders/{FOLDER}">Nhạc nhẹ</a>')
        child = html_body(f'<a href="https://drive.google.com/file/d/{CID}/view">Hai.flac</a>')
        sess = FakeSession([FakeResponse(200, root), FakeResponse(200, child)])
        items = await sources.scan_google(sess, {'id': 'source1', 'folder_id': FID, 'api_key': ''})
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]['title'], 'Một')
        self.assertEqual(items[0]['cover_id'], COVER)
        self.assertEqual(items[1]['folder'], 'Nhạc nhẹ')
        self.assertEqual(len(sess.calls), 2)
        self.assertTrue(all(call[0].endswith('/embeddedfolderview') for call in sess.calls))
    async def test_access_denied_keeps_error(self):
        sess = FakeSession([FakeResponse(403, '')])
        with self.assertRaises(sources.SourceError) as ex:
            await sources.scan_google(sess, {'id':'src', 'folder_id':FID, 'api_key':''})
        self.assertEqual(ex.exception.code, 'PUBLIC_FOLDER_PRIVATE')
    async def test_bad_html_not_silently_empty(self):
        sess = FakeSession([FakeResponse(200, '<html><head><title>Google Drive</title></head><body>Changed layout</body></html>')])
        with self.assertRaises(sources.SourceError) as ex:
            await sources.scan_google(sess, {'id':'src', 'folder_id':FID, 'api_key':''})
        self.assertEqual(ex.exception.code, 'PUBLIC_FOLDER_FORMAT')

if __name__ == '__main__': unittest.main()
