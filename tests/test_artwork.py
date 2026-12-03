"""Cover regression tests: sources, embedded metadata, online matching and cache."""
import asyncio
import base64
from pathlib import Path
import struct
import tempfile
import time
import types
import unittest
from uuid import uuid4

from test_multiroom import CloudManager, FakeHass, SourceError, ROOT
from mpc_tests.artwork import (_id3_apic, _flac_picture, _image_mime, _trusted_cover_redirect,
                               choose_musicbrainz_releases, extract_embedded_cover)
from mpc_tests.local_sources import scan_local_source

JPEG = b'\xff\xd8\xff\xe0' + b'fake jpeg data bytes' + b'\xff\xd9'


def synchsafe(n):
    return bytes([(n>>21)&127,(n>>14)&127,(n>>7)&127,n&127])


def tagged_mp3(image):
    apic = b'\x00image/jpeg\x00\x03\x00' + image
    frame = b'APIC'+len(apic).to_bytes(4,'big')+b'\x00\x00'+apic
    return b'ID3\x03\x00\x00'+synchsafe(len(frame))+frame + b'\x00'*128


def flac_with_cover(image):
    block=(3).to_bytes(4,'big')+len(b'image/jpeg').to_bytes(4,'big')+b'image/jpeg'+(0).to_bytes(4,'big')+(500).to_bytes(4,'big')*2+(24).to_bytes(4,'big')+(0).to_bytes(4,'big')+len(image).to_bytes(4,'big')+image
    return b'fLaC'+bytes([0x80|6])+len(block).to_bytes(3,'big')+block


class ArtworkParsing(unittest.TestCase):
    def test_id3_apic_and_flac_cover(self):
        self.assertEqual(_id3_apic(tagged_mp3(JPEG)), JPEG)
        self.assertEqual(_flac_picture(flac_with_cover(JPEG)), JPEG)
        self.assertIsNone(_id3_apic(b'not-an-id3'))
        self.assertIsNone(_flac_picture(b'not-a-flac'))

    def test_image_limits_and_bad_content(self):
        self.assertEqual(_image_mime(JPEG),'image/jpeg')
        self.assertEqual(_image_mime(b'\x89PNG\r\n\x1a\n' + b'a'), 'image/png')
        self.assertEqual(_image_mime(b'not an image'),'')
        self.assertEqual(_image_mime(b'\xff\xd8\xff' + b'X'*1_500_000),'')

    def test_choose_release_only_if_exact_and_unambiguous(self):
        a=str(uuid4()); b=str(uuid4())
        data=[{'title':'Anh Đã Không Biết Cách Yêu Em','artist-credit':[{'name':'Ca sĩ A'}],
               'releases':[{'id':a}]},
              {'title':'Anh Da Khong Biet Cach Yeu Em','artist-credit':[{'name':'Ca sĩ B'}],
               'releases':[{'id':b}]}]
        self.assertEqual(choose_musicbrainz_releases(data,'Anh Đã Không Biết Cách Yêu Em','Ca sĩ A'),[a])
        self.assertEqual(choose_musicbrainz_releases(data,'Anh Đã Không Biết Cách Yêu Em','Không rõ nghệ sĩ'),[])
        self.assertEqual(choose_musicbrainz_releases(data,'Bình Yên','Ca sĩ A'),[])

    def test_no_online_album_guess_with_unknown_artist(self):
        from uuid import uuid4
        recordings=[{'title':'Perfectly Named Song','artist-credit':[{'name':'One artist'}],
                     'releases':[{'id':str(uuid4())}]}]
        for artist in ('', 'Không rõ nghệ sĩ', 'Unknown Artist'):
            self.assertEqual(choose_musicbrainz_releases(recordings,'Perfectly Named Song',artist),[])

    def test_reject_untrusted_redirect_and_invalid_mbid(self):
        self.assertTrue(_trusted_cover_redirect('https://s3.us.archive.org/download/album/front-500.jpg'))
        for url in ('https://127.0.0.1/test', 'http://archive.org/pic',
                    'https://archive.org.evil.example/pic', 'https://user:pass@archive.org/pic'):
            self.assertFalse(_trusted_cover_redirect(url),url)
        bogus=[{'title':'Same song','artist-credit':[{'name':'Artist'}],
                'releases':[{'id':'https://evil.test'}, {'id':'not-valid'}]}]
        self.assertEqual(choose_musicbrainz_releases(bogus,'Same song','Artist'),[])


class LocalCoverTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.music=self.base/'Music'
        self.music.mkdir()
        self.source={'id':'src', 'kind':'nas', 'url':str(self.music), 'local_path':str(self.music)}

    def test_source_specific_file_before_folder_cover(self):
        (self.music/'folder.jpg').write_bytes(JPEG)
        (self.music/'Artist - Track.jpg').write_bytes(JPEG)
        (self.music/'Artist - Track.mp3').write_bytes(b'test')
        (self.music/'Artist - Other.mp3').write_bytes(b'test')
        tracks=scan_local_source(self.source,[str(self.base)])
        covers={t['name']:t['cover_id'] for t in tracks}
        self.assertEqual(covers['Artist - Track.mp3'],'Artist - Track.jpg')
        self.assertEqual(covers['Artist - Other.mp3'],'folder.jpg')

    def test_embedded_is_read_from_allowed_root_only(self):
        (self.music/'Test.mp3').write_bytes(tagged_mp3(JPEG))
        (self.music/'Test.flac').write_bytes(flac_with_cover(JPEG))
        self.assertEqual(extract_embedded_cover(self.source, {'name':'Test.mp3','file_id':'Test.mp3'}, [str(self.base)]),JPEG)
        self.assertEqual(extract_embedded_cover(self.source, {'name':'Test.flac','file_id':'Test.flac'}, [str(self.base)]),JPEG)
        with self.assertRaises(SourceError):
            extract_embedded_cover(self.source, {'name':'Test.mp3','file_id':'../Test.mp3'}, [str(self.base)])


class FakeContent:
    def __init__(self,content):self.payload=content
    async def read(self,n):return self.payload[:n]
class FakeReply:
    def __init__(self,status,content=b'',headers=None):
        self.status=status;self.content=FakeContent(content);self.headers=headers or {}
    async def __aenter__(self):return self
    async def __aexit__(self,*args):return None
class FakeSession:
    def __init__(self,mapping):self.mapping=mapping;self.calls=[]
    def get(self,url,**kwargs):
        self.calls.append((url,kwargs))
        return self.mapping[url]


class ArtworkManagerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.hass=FakeHass()
        self.entry=types.SimpleNamespace(entry_id='testartwork', data={'speakers':[]},options={})
        self.manager=CloudManager(self.hass,self.entry)
        self.track={'id':'src:abc','source_id':'src','file_id':'File.mp3','name':'File.mp3',
                    'title':'A Song','artist':'A Singer','modified':'123', 'size':100,'cover_id':'', 'favorite':False}
        self.manager.tracks[self.track['id']]=self.track
        self.manager.sources['src']={'kind':'google_drive','id':'src','api_key':''}
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.manager.artwork.cache_dir=Path(self.tmp.name)

    async def test_image_cache_signed_url_and_persistence_schema(self):
        resolver=self.manager.artwork
        await resolver._record(dict(self.track),JPEG,'embedded',time.time()+1000)
        public=self.manager.public_track(self.track)
        self.assertEqual(public['cover_source'],'embedded')
        self.assertIn('/artwork/',public['cover_url'])
        from urllib.parse import parse_qs,urlparse
        qs=parse_qs(urlparse(public['cover_url']).query)
        self.assertTrue(self.manager.validate_signature(self.track['id'],'artwork',qs['exp'][0],qs['sig'][0]))
        self.assertFalse(self.manager.validate_signature(self.track['id'],'stream',qs['exp'][0],qs['sig'][0]))
        path,mime=resolver.image_file(self.track)
        self.assertEqual(mime,'image/jpeg')
        self.assertEqual(path.read_bytes(),JPEG)
        self.assertNotIn('file_id',public)

    async def test_source_file_wins_over_internet(self):
        self.track['cover_id']='folder.jpg'
        await self.manager.artwork.ensure(dict(self.track))
        self.assertEqual(self.manager.artwork.index[self.track['id']]['provider'],'source')
        self.assertIn('/cover/',self.manager.public_track(self.track)['cover_url'])

    async def test_cache_invalidated_by_source_modify(self):
        resolver=self.manager.artwork
        await resolver._record(dict(self.track),JPEG,'musicbrainz-coverartarchive',time.time()+1000)
        self.assertIn('/artwork/',self.manager.public_track(self.track)['cover_url'])
        self.track['modified']='new'
        self.assertFalse(resolver.image_file(self.track))
        self.assertNotIn('cover_url',self.manager.public_track(self.track))

    async def test_musicbrainz_cover_archive_fetch_validated_redirect(self):
        import json
        recording={'title':'A Song','artist-credit':[{'name':'A Singer'}],
                    'releases':[{'id':'f268b8bc-2768-426b-901b-c7966e76de29'}]}
        search='https://musicbrainz.org/ws/2/recording/'
        cover='https://coverartarchive.org/release/f268b8bc-2768-426b-901b-c7966e76de29/front-500'
        target='https://archive.org/download/cover/art.jpg'
        self.manager.session=FakeSession({search:FakeReply(200,json.dumps({'recordings':[recording]}).encode()),
                                          cover:FakeReply(307,headers={'Location':target}),
                                          target:FakeReply(200,JPEG,{'Content-Type':'image/jpeg'})})
        data=await self.manager.artwork._online_cover(self.track)
        self.assertEqual(data,JPEG)
        self.assertEqual(len(self.manager.session.calls),3)
        self.assertEqual(self.manager.session.calls[0][1]['allow_redirects'],False)

    async def test_never_follow_untrusted_cover_redirect(self):
        import json
        recording={'title':'A Song','artist-credit':[{'name':'A Singer'}],
                    'releases':[{'id':'f268b8bc-2768-426b-901b-c7966e76de29'}]}
        search='https://musicbrainz.org/ws/2/recording/'
        cover='https://coverartarchive.org/release/f268b8bc-2768-426b-901b-c7966e76de29/front-500'
        self.manager.session=FakeSession({search:FakeReply(200,json.dumps({'recordings':[recording]}).encode()),
                                          cover:FakeReply(307,headers={'Location':'https://evil.test/private'})})
        self.assertIsNone(await self.manager.artwork._online_cover(self.track))
        self.assertEqual(len(self.manager.session.calls),2)


if __name__=='__main__':unittest.main()

class ArtworkHttpTests(unittest.IsolatedAsyncioTestCase):
    async def test_signed_private_artwork_route_and_head(self):
        from aiohttp import web
        from urllib.parse import parse_qs, urlparse
        from test_local_nas import local_http
        import hashlib
        hass=FakeHass()
        entry=types.SimpleNamespace(entry_id='testroute',data={'speakers':[]},options={})
        manager=CloudManager(hass,entry)
        track={'id':'src:sample','source_id':'src','file_id':'sample.mp3','name':'sample.mp3',
               'title':'Sample','artist':'Singer','modified':'1','size':10,'cover_id':''}
        manager.tracks[track['id']]=track
        manager.sources['src']={'id':'src','kind':'nas','url':'/media/demo'}
        with tempfile.TemporaryDirectory() as directory:
            manager.artwork.cache_dir=Path(directory)
            await manager.artwork._record(track,JPEG,'embedded',time.time()+1000)
            url=manager.public_track(track)['cover_url']
            query={k:v[0] for k,v in parse_qs(urlparse(url).query).items()}
            req=types.SimpleNamespace(app={'hass':types.SimpleNamespace(data={'media_player_cloud':{'testroute':manager}})},query=query)
            view=local_http.CloudStreamView()
            response=await view._serve(req,'artwork','testroute','src:sample',head=False)
            self.assertEqual(response.status,200)
            self.assertEqual(response.body,JPEG)
            self.assertEqual(response.headers['Content-Type'],'image/jpeg')
            head=await view._serve(req,'artwork','testroute','src:sample',head=True)
            self.assertEqual(head.status,200)
            self.assertEqual(head.headers['Content-Length'],str(len(JPEG)))
            req.query={'exp':query['exp'],'sig':'00'*32}
            with self.assertRaises(web.HTTPForbidden):
                await view._serve(req,'artwork','testroute','src:sample',head=False)
