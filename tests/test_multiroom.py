"""Offline session, multi-output and control tests using minimal Home Assistant fakes."""
import asyncio
import importlib.util
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'custom_components/media_player_cloud'
package = types.ModuleType('mpc_tests')
package.__path__ = [str(ROOT)]
sys.modules['mpc_tests'] = package


def module(name, **symbols):
    obj = types.ModuleType(name)
    obj.__dict__.update(symbols)
    sys.modules[name] = obj
    return obj


class FakeStore:
    def __init__(self, *args):
        self.saved = None

    def async_delay_save(self, fn, delay):
        self.saved = fn()

    async def async_save(self, data):
        self.saved = data


class FakeService:
    def __init__(self):
        self.calls = []
        self.fail = set()

    async def async_call(self, domain, service, data, blocking=True):
        self.calls.append((domain, service, data))
        if (service, data['entity_id']) in self.fail:
            raise RuntimeError('device is offline')


class FakeState:
    def __init__(self, name, state='idle'):
        self.name = name
        self.state = state
        self.attributes = {}


class FakeStates:
    def __init__(self):
        self.items = {'media_player.a': FakeState('Speaker A'), 'media_player.b': FakeState('Speaker B')}

    def get(self, entity_id):
        return self.items.get(entity_id)


class FakeHass:
    def __init__(self):
        self.services = FakeService()
        self.states = FakeStates()
        self.config = types.SimpleNamespace(path=lambda *parts: str(Path('/tmp') / 'aura-test-cache' / Path(*parts)))

    def async_create_background_task(self, coroutine, name):
        return asyncio.create_task(coroutine, name=name)

    async def async_add_executor_job(self, function, *args):
        return await asyncio.to_thread(function, *args)


module('homeassistant')
module('homeassistant.helpers')
module('homeassistant.helpers.storage', Store=FakeStore)
module('homeassistant.helpers.aiohttp_client', async_get_clientsession=lambda hass: object())
module('homeassistant.helpers.event', async_track_time_interval=lambda *a: lambda: None,
       async_track_state_change_event=lambda *a: lambda: None)
module('homeassistant.helpers.network', get_url=lambda hass, **kwargs: 'http://homeassistant.local:8123')
module('homeassistant.core', callback=lambda fn: fn)
for name in ('const', 'sources'):
    spec = importlib.util.spec_from_file_location(f'mpc_tests.{name}', ROOT / f'{name}.py')
    obj = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = obj
    spec.loader.exec_module(obj)
spec = importlib.util.spec_from_file_location('mpc_tests.manager', ROOT / 'manager.py')
obj = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = obj
spec.loader.exec_module(obj)
CloudManager = obj.CloudManager
SourceError = sys.modules['mpc_tests.sources'].SourceError


class ManagerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.hass = FakeHass()
        entry = types.SimpleNamespace(entry_id='instance', data={'speakers': ['media_player.a', 'media_player.b'], 'base_url': 'http://homeassistant.local:8123'}, options={})
        self.manager = CloudManager(self.hass, entry)
        self.manager.tracks = {'first': {'id': 'first', 'source_id': 'src', 'name': 'First.mp3', 'title': 'First', 'artist': 'A', 'mime': 'audio/mpeg', 'file_id': 'id1'},
                               'second': {'id': 'second', 'source_id': 'src', 'name': 'Second.mp3', 'title': 'Second', 'artist': 'B', 'mime': 'audio/mpeg', 'file_id': 'id2'}}
        self.manager.position_updated_at = obj.time.time()

    async def test_multi_speaker_play_pause_stop(self):
        events = []
        self.manager.subscribe(lambda: events.append(self.manager.status()['revision']))
        result = await self.manager.play('first', outputs=['media_player.a', 'media_player.b'])
        self.assertEqual(result['outputs'], ['media_player.a', 'media_player.b'])
        self.assertEqual([x[1] for x in self.hass.services.calls], ['play_media', 'play_media'])
        self.assertTrue(self.manager.playing)
        self.assertEqual(self.manager.status()['selected_outputs'], ['media_player.a', 'media_player.b'])
        await self.manager.control('pause')
        self.assertFalse(self.manager.playing)
        self.assertEqual([x[1] for x in self.hass.services.calls[-2:]], ['media_pause', 'media_pause'])
        await self.manager.control('resume')
        self.assertTrue(self.manager.playing)
        await self.manager.control('stop')
        self.assertFalse(self.manager.playing)
        self.assertGreaterEqual(len(events), 4)

    async def test_grouping_uses_native_join_and_leader(self):
        result = await self.manager.play('first', outputs=['media_player.a', 'media_player.b'], grouped=True)
        self.assertEqual(result['grouped'], True)
        self.assertEqual([x[1] for x in self.hass.services.calls], ['join', 'play_media'])
        self.assertEqual(self.hass.services.calls[0][2]['group_members'], ['media_player.b'])
        await self.manager.control('pause')
        self.assertEqual([x[2]['entity_id'] for x in self.hass.services.calls if x[1] == 'media_pause'], ['media_player.a'])
        await self.manager.control('volume', 0.35)
        self.assertEqual(len([x for x in self.hass.services.calls if x[1] == 'volume_set']), 2)
        await self.manager.control('stop')
        self.assertTrue(self.manager.status()['stopped'])
        await self.manager.play('second', outputs=[])
        self.assertEqual(len([x for x in self.hass.services.calls if x[1] == 'unjoin']), 1)

    async def test_browser_takes_over_and_remote_stop(self):
        await self.manager.play('first', outputs=['media_player.a', 'media_player.b'])
        self.hass.services.calls.clear()
        await self.manager.play('second', outputs=[])
        self.assertEqual(self.manager.status()['playback_mode'], 'browser')
        self.assertEqual(self.manager.status()['selected_outputs'], [])
        self.assertEqual(len([x for x in self.hass.services.calls if x[1] == 'media_stop']), 2)
        await self.manager.control('pause')
        self.assertFalse(self.manager.playing)
        await self.manager.control('resume')
        self.assertTrue(self.manager.playing)

    async def test_partial_failures_and_permissions(self):
        self.hass.services.fail.add(('play_media', 'media_player.b'))
        result = await self.manager.play('first', outputs=['media_player.a', 'media_player.b'])
        self.assertEqual(result['outputs'], ['media_player.a'])
        self.assertEqual(len(result['failures']), 1)
        with self.assertRaises(SourceError):
            await self.manager.play('first', outputs=['media_player.not_configured'])

    async def test_ended_events_idempotent(self):
        await self.manager.play('first', outputs=[], queue=['first', 'second'])
        await asyncio.gather(self.manager.control('ended', expected_track_id='first'),
                             self.manager.control('ended', expected_track_id='first'))
        self.assertEqual(self.manager.current_track_id, 'second')
        await self.manager.control('ended', expected_track_id='first')
        self.assertEqual(self.manager.current_track_id, 'second')

    async def test_settings_sync(self):
        await self.manager.control('shuffle', True)
        await self.manager.control('repeat', 'one')
        self.assertTrue(self.manager.status()['shuffle'])
        self.assertEqual(self.manager.status()['repeat'], 'one')
        with self.assertRaises(SourceError):
            await self.manager.control('repeat', 'invalid')


if __name__ == '__main__':
    unittest.main()
