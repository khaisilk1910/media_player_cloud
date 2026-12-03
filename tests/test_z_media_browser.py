"""Fake-HA smoke tests for native BrowseMedia and media-player methods."""
import importlib.util
from enum import IntFlag
from pathlib import Path
import sys
import types
import unittest
from test_multiroom import CloudManager, FakeHass

ROOT=Path(__file__).resolve().parents[1]/'custom_components'/'media_player_cloud'
module=types.ModuleType('homeassistant.components.media_player')

class Feature(IntFlag):
    PLAY=1;PAUSE=2;STOP=4;PLAY_MEDIA=8;NEXT_TRACK=16;PREVIOUS_TRACK=32
    SEEK=64;VOLUME_SET=128;VOLUME_MUTE=256;SHUFFLE_SET=512;REPEAT_SET=1024;BROWSE_MEDIA=2048
class BrowseMedia:
    def __init__(self,**kwargs):self.__dict__.update(kwargs)
class BrowseError(Exception):pass
class Player:
    pass
module.BrowseError=BrowseError
module.BrowseMedia=BrowseMedia
module.MediaClass=types.SimpleNamespace(DIRECTORY='directory',TRACK='track')
module.MediaType=types.SimpleNamespace(MUSIC='music')
module.MediaPlayerDeviceClass=types.SimpleNamespace(SPEAKER='speaker')
module.MediaPlayerEntity=Player
module.MediaPlayerEntityFeature=Feature
module.MediaPlayerState=types.SimpleNamespace(IDLE='idle',PLAYING='playing',PAUSED='paused')
sys.modules[module.__name__]=module
spec=importlib.util.spec_from_file_location('mpc_tests.media_player',ROOT/'media_player.py')
entity_module=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=entity_module
spec.loader.exec_module(entity_module)

class BrowseTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.hass=FakeHass()
        entry=types.SimpleNamespace(entry_id='entry',title='Test AURA',data={'speakers':[]},options={})
        self.m=CloudManager(self.hass,entry)
        self.m.sources={'src':{'id':'src','name':'Music Storage','kind':'local'}}
        self.m.tracks={
           'root':{'id':'root','source_id':'src','title':'Root Song','name':'Root.mp3','artist':'A','folder':'','mime':'audio/mpeg'},
           'one':{'id':'one','source_id':'src','title':'Jazz Song','name':'Jazz.mp3','artist':'A','folder':'Jazz','mime':'audio/mpeg'},
           'two':{'id':'two','source_id':'src','title':'Live Song','name':'Live.mp3','artist':'A','folder':'Jazz/Live','mime':'audio/mpeg'},
        }
        self.entity=entity_module.MediaPlayerCloudEntity(self.m)

    async def test_root_and_nested_folder(self):
        root=await self.entity.async_browse_media()
        self.assertEqual(root.children[0].media_content_id,'source:src')
        source=await self.entity.async_browse_media(media_content_id='source:src')
        self.assertEqual([c.title for c in source.children],['Jazz','Root Song'])
        jazz=await self.entity.async_browse_media(media_content_id='folder:src:Jazz')
        self.assertEqual([c.title for c in jazz.children],['Live','Jazz Song'])
        leaf=await self.entity.async_browse_media(media_content_id='folder:src:Jazz/Live')
        self.assertEqual(leaf.children[0].media_content_id,'two')
        self.assertTrue(leaf.children[0].can_play)

    async def test_play_browse_track_or_folder(self):
        await self.entity.async_play_media('music','one')
        self.assertEqual(self.m.current_track_id,'one')
        await self.entity.async_play_media('music','folder:src:Jazz')
        self.assertIn(self.m.current_track_id,['one','two'])
        self.assertEqual(set(self.m.queue),{'one','two'})
        with self.assertRaises(BrowseError):
            await self.entity.async_play_media('music','unknown')
        with self.assertRaises(BrowseError):
            await self.entity.async_browse_media(media_content_id='source:missing')

    async def test_ha_volume_mute_shuffle_repeat(self):
        await self.entity.async_set_volume_level(.27)
        self.assertAlmostEqual(self.entity.volume_level,.27)
        await self.entity.async_mute_volume(True)
        self.assertTrue(self.entity.is_volume_muted)
        await self.entity.async_set_shuffle(True)
        self.assertTrue(self.entity.shuffle)
        await self.entity.async_set_repeat('one')
        self.assertEqual(self.entity.repeat,'one')
        self.assertTrue(entity_module.FEATURES & Feature.BROWSE_MEDIA)

if __name__=='__main__':unittest.main()
