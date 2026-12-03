"""Standalone cloud scanner tests (Home Assistant package not required)."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest

ROOT=Path(__file__).resolve().parents[1]/'custom_components/media_player_cloud'
package=types.ModuleType('cloud_tests');package.__path__=[str(ROOT)];sys.modules['cloud_tests']=package
for name in ('const','sources'):
    spec=importlib.util.spec_from_file_location(f'cloud_tests.{name}',ROOT/f'{name}.py')
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
sources=sys.modules['cloud_tests.sources']

class Response:
    def __init__(self,status,body):self.status=status;self.body=body
    async def __aenter__(self):return self
    async def __aexit__(self,*args):return False
    async def json(self,**kwargs):return self.body

class Session:
    def __init__(self,responses):self.responses=list(responses);self.calls=[]
    def get(self,url,**kwargs):
        self.calls.append((url,kwargs))
        if not self.responses:raise AssertionError(f'Unexpected HTTP call {url}')
        status,body=self.responses.pop(0)
        return Response(status,body)

class ParserTests(unittest.TestCase):
    def test_google_folder(self):
        m=sources.validate_source('google_drive','https://drive.google.com/drive/folders/ABCDEFGHIJKLMNOPQRST?resourcekey=123','KEY')
        self.assertEqual(m['folder_id'],'ABCDEFGHIJKLMNOPQRST')
        self.assertEqual(m['resource_key'],'123')
    def test_onedrive_token(self):
        m=sources.validate_source('onedrive','https://1drv.ms/f/s!example',access_token='token')
        self.assertTrue(m['share_id'].startswith('u!'))
    def test_google_key_optional_for_public_folder(self):
        m = sources.validate_source('google_drive','https://drive.google.com/drive/folders/ABCDEFGHIJKLMNOPQRST')
        self.assertEqual(m['folder_id'], 'ABCDEFGHIJKLMNOPQRST')
    def test_ssrf_rejected(self):
        for url in ('http://127.0.0.1/internal','https://localhost/drive/folders/ABCDEFGHIJKLMNOPQRST',
                    'https://drive.google.com.evil.example/drive/folders/ABCDEFGHIJKLMNOPQRST'):
            with self.assertRaises(sources.SourceError):sources.validate_source('google_drive',url,'KEY')
    def test_audio(self):
        self.assertTrue(sources.is_audio('Artist - title.FLAC'))
        self.assertFalse(sources.is_audio('document.pdf'))

class AsyncScannerTests(unittest.IsolatedAsyncioTestCase):
    async def test_google_nested_and_cover(self):
        session=Session([
            (200,{'id':'rootfolder','mimeType':'application/vnd.google-apps.folder'}),
            (200,{'files':[{'id':'cover1','name':'cover.jpg','mimeType':'image/jpeg'},
                 {'id':'song1','name':'Artist - My Song.mp3','mimeType':'audio/mpeg','size':'123','modifiedTime':'2026-01-01'},
                 {'id':'childfolder','name':'Jazz','mimeType':'application/vnd.google-apps.folder'}]}),
            (200,{'files':[{'id':'song2','name':'Golden Hour.flac','mimeType':'audio/flac'}]}),
        ])
        source={'id':'src','folder_id':'rootfolder','api_key':'key'}
        tracks=await sources.scan_google(session,source)
        self.assertEqual(len(tracks),2)
        self.assertEqual(tracks[0]['cover_id'],'cover1')
        self.assertEqual(tracks[0]['artist'],'Artist')
        self.assertEqual(tracks[0]['title'],'My Song')
        self.assertEqual(tracks[1]['folder'],'Jazz')
        self.assertEqual(len(session.calls),3)
    async def test_google_403_is_error_not_empty(self):
        session=Session([(403,{})])
        with self.assertRaises(sources.SourceError) as cm:
            await sources.scan_google(session,{'id':'x','folder_id':'root','api_key':'key'})
        self.assertEqual(cm.exception.code,'AUTH_DENIED')
    async def test_onedrive_folder(self):
        session=Session([
            (200,{'id':'root','folder':{},'parentReference':{'driveId':'drive1'}}),
            (200,{'value':[{'id':'folder1','name':'Live','folder':{},'parentReference':{'driveId':'drive1'}},
                  {'id':'cover1','name':'folder.jpg','file':{'mimeType':'image/jpeg'}},
                  {'id':'song1','name':'Moon.flac','file':{'mimeType':'audio/flac'}}]}),
            (200,{'value':[{'id':'song2','name':'Festival.ogg','file':{'mimeType':'audio/ogg'}}]}),
        ])
        tracks=await sources.scan_onedrive(session,{'id':'src','share_id':'share','access_token':'test'})
        self.assertEqual(len(tracks),2)
        self.assertEqual(tracks[0]['cover_id'],'cover1')
        self.assertEqual(tracks[1]['folder'],'Live')
        self.assertEqual(tracks[1]['drive_id'],'drive1')

if __name__=='__main__':unittest.main()
