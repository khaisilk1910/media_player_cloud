"""Additional regressions: volume/mute, signed download and HA control."""
from pathlib import Path
import asyncio
import unittest

# Test modules installed by test_multiroom/test_local_nas use minimal HA fakes.
from test_multiroom import CloudManager, FakeHass, obj, SourceError
from test_local_nas import LocalHttpTests, local_http


class VolumeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.hass=FakeHass()
        entry=type('Entry',(),{'entry_id':'instance','data':{'speakers':['media_player.a','media_player.b'],
          'base_url':'http://homeassistant.local:8123'},'options':{}})()
        self.manager=CloudManager(self.hass,entry)
        self.manager.tracks={'first':{'id':'first','source_id':'src','name':'Album.mp3',
          'title':'Album','artist':'A','mime':'audio/mpeg','file_id':'x'}}

    async def test_volume_before_play_and_two_speakers(self):
        self.assertEqual(self.manager.current_track_id,'')
        await self.manager.control('volume',.34,outputs=['media_player.a','media_player.b'])
        calls=self.hass.services.calls
        self.assertEqual(len(calls),2)
        self.assertTrue(all(c[1]=='volume_set' and c[2]['volume_level']==.34 for c in calls))
        self.assertFalse(self.manager.selected_outputs)

    async def test_volume_bounds_and_invalid_floats(self):
        for val in ('abc',None,float('nan'),float('inf'),-0.1,1.1):
            with self.subTest(value=val), self.assertRaises(SourceError):
                await self.manager.control('volume',val,outputs=['media_player.a'])
        self.assertEqual(self.hass.services.calls,[])
        with self.assertRaises(SourceError):
            await self.manager.control('volume',.5,outputs=['media_player.unknown'])

    async def test_browser_volume_and_mute_persist(self):
        await self.manager.control('volume',.17,outputs=[])
        await self.manager.control('mute',True,outputs=[])
        self.assertAlmostEqual(self.manager.status()['browser_volume'],.17)
        self.assertTrue(self.manager.status()['browser_muted'])
        self.assertAlmostEqual(self.manager._snapshot()['browser_volume'],.17)
        self.assertTrue(self.manager._snapshot()['browser_muted'])
        self.assertFalse(self.hass.services.calls)

    async def test_mute_multiple_speakers(self):
        await self.manager.control('mute',True,outputs=['media_player.a','media_player.b'])
        self.assertEqual(len(self.hass.services.calls),2)
        self.assertTrue(all(x[1]=='volume_mute' and x[2]['is_volume_muted'] for x in self.hass.services.calls))

    async def test_volume_errors_are_reported(self):
        self.hass.services.fail.add(('volume_set','media_player.b'))
        with self.assertRaises(SourceError) as exc:
            await self.manager.control('volume',.41,outputs=['media_player.a','media_player.b'])
        self.assertEqual(exc.exception.code,'SPEAKER_CONTROL_FAILED')
        self.assertIn('media_player.b',str(exc.exception))

    def test_signed_download_is_separate_from_stream(self):
        stream=self.manager.signed_path('first',lifetime=600)
        down=self.manager.signed_path('first','download',lifetime=600)
        from urllib.parse import urlparse,parse_qs
        def check(url,kind):
            p=urlparse(url);q={k:v[0] for k,v in parse_qs(p.query).items()}
            self.assertTrue(self.manager.validate_signature('first',kind,q['exp'],q['sig']))
            return q
        q=check(stream,'stream')
        d=check(down,'download')
        self.assertFalse(self.manager.validate_signature('first','stream',d['exp'],d['sig']))
        self.assertNotEqual(stream,down)


class DownloadDispositionTests(unittest.TestCase):
    def test_filename_escapes_crlf_and_path(self):
        name=local_http._download_disposition({'name':'A\\B/Track\r\n.mp3'})
        self.assertIn('attachment;',name)
        self.assertNotIn('\r',name)
        self.assertNotIn('\n',name)
        self.assertNotIn('/',name.split('filename=')[1].split(';')[0])

    def test_unicode_filename_rfc5987(self):
        name=local_http._download_disposition({'name':'Nhac Test.mp3'})
        self.assertIn("filename*=UTF-8''",name)
