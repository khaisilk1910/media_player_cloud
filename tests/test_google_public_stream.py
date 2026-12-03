"""Verify public download negotiation; no files downloaded, no live network."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from aiohttp import web

BASE = Path(__file__).resolve().parents[1] / 'custom_components' / 'media_player_cloud'
PKG = 'public_stream_tests'
pkg = types.ModuleType(PKG)
pkg.__path__ = [str(BASE)]
sys.modules[PKG] = pkg
constspec=importlib.util.spec_from_file_location(f'{PKG}.const', BASE/'const.py')
mod=importlib.util.module_from_spec(constspec)
sys.modules[constspec.name]=mod
constspec.loader.exec_module(mod)
for name in ('homeassistant', 'homeassistant.components', 'homeassistant.components.http'):
    if name not in sys.modules:
        sys.modules[name] = types.ModuleType(name)
sys.modules['homeassistant.components.http'].HomeAssistantView = type('HomeAssistantView', (), {})
spec = importlib.util.spec_from_file_location(f'{PKG}.http', BASE/'http.py')
http=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=http
spec.loader.exec_module(http)

class Content:
    def __init__(self, raw): self.raw=raw
    async def read(self, n): return self.raw[:n]

class Response:
    def __init__(self, status=200, mime='audio/mpeg', body='', location=None):
        self.status=status
        self.headers={'Content-Type': mime}
        if location: self.headers['Location']=location
        self.content=Content(body.encode() if isinstance(body,str) else body)
        self.released=False
    def release(self): self.released=True

class Session:
    def __init__(self, responses): self.responses=list(responses);self.urls=[]
    async def get(self, url, **kwargs):
        self.urls.append(url)
        assert kwargs['allow_redirects'] is False
        return self.responses.pop(0)

class StreamTests(unittest.IsolatedAsyncioTestCase):
    async def test_download_direct(self):
        response=Response()
        session=Session([response])
        async with http._google_public_stream(session, 'ABCDEFG123456789012345678901', {'Range':'bytes=500-'}) as upstream:
            self.assertIs(upstream,response)
        self.assertTrue(response.released)
        self.assertIn('/uc?',session.urls[0])

    async def test_google_redirect_allowed(self):
        a=Response(302, 'text/html', location='https://drive.usercontent.google.com/download?id=ABC')
        b=Response()
        async with http._google_public_stream(Session([a,b]), 'ABCDEFG123456789012345678901', {}) as upstream:
            self.assertIs(upstream,b)
        self.assertTrue(a.released)
        self.assertTrue(b.released)

    async def test_confirmation_form(self):
        a=Response(200,'text/html','<form id="download-form" action="https://drive.usercontent.google.com/download"><input name="id" value="abc"><input name="confirm" value="t"></form>')
        b=Response()
        sess=Session([a,b])
        async with http._google_public_stream(sess,'ABCDEFG123456789012345678901',{}) as stream:
            self.assertIs(stream,b)
        self.assertIn('confirm=t',sess.urls[-1])
        self.assertIn('id=abc',sess.urls[-1])

    async def test_reject_external_redirect(self):
        sess=Session([Response(302,'text/html',location='https://127.0.0.1/private')])
        with self.assertRaises(web.HTTPBadGateway):
            async with http._google_public_stream(sess,'ABCDEFG123456789012345678901',{}): pass
        self.assertEqual(len(sess.urls),1)

    async def test_html_not_audio(self):
        sess=Session([Response(200,'text/html','<html>Not public</html>')])
        with self.assertRaises(web.HTTPBadGateway):
            async with http._google_public_stream(sess,'ABCDEFG123456789012345678901',{}): pass

if __name__=='__main__':unittest.main()
