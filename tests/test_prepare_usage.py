import fcntl
import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
from prepare_usage import prepare


class UsageTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.state = pathlib.Path(self.directory.name)
        self.cluster = Mock(state=self.state, config={'token_limit': 256, 'token_window': '1m',
                            'model_namespace': 'demo', 'native_name': 'native', 'external_name': 'external'})
        self.cluster.get.return_value = {'spec': {'host': 'maas.example.com'}}
        self.pause = Mock()
        self.call = Mock(side_effect=[{'http_status': code, 'response': {'usage': {'total_tokens': 100}}}
                                      for code in (200, 429, 200, 200, 429, 200)])
        self.output = redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def prepare(self, session='workshop', apply=True):
        return prepare(self.cluster, session, '/private/key', apply, call=self.call, pause=self.pause)

    def test_preview_makes_no_http_call_and_does_not_reserve_session(self):
        self.assertIsNone(self.prepare(apply=False))
        self.call.assert_not_called()
        self.assertFalse((self.state / 'usage-sessions/workshop.json').exists())

    def test_complete_session_is_not_replayed(self):
        first = self.prepare()
        second = self.prepare()
        self.assertEqual(first, second)
        self.assertEqual(self.call.call_count, 6)
        self.assertEqual(first['summary'], {'requests': 6, 'successful_requests': 4,
                         'rate_limited_requests': 2, 'response_total_tokens': 400})
        self.assertEqual(self.pause.call_count, 2)

    def test_intent_is_saved_before_call_and_interruption_is_not_replayed(self):
        def interrupted(*args):
            marker = json.loads((self.state / 'usage-sessions/workshop.json').read_text())
            self.assertEqual(marker['status'], 'running')
            raise KeyboardInterrupt()
        self.call.side_effect = interrupted
        with self.assertRaises(KeyboardInterrupt):
            self.prepare()
        with self.assertRaisesRegex(RuntimeError, 'aucun renvoi automatique'):
            self.prepare()
        self.assertEqual(self.call.call_count, 1)

    def test_concurrent_session_is_rejected(self):
        path = self.state / 'usage-sessions'
        path.mkdir()
        with (path / 'workshop.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(RuntimeError, 'déjà en cours'):
                self.prepare()
        self.call.assert_not_called()

    def test_absence_of_quota_rejection_stops_at_eight_calls(self):
        self.call.side_effect = None
        self.call.return_value = {'http_status': 200, 'response': {}}
        with self.assertRaisesRegex(RuntimeError, 'Pas de 429'):
            self.prepare()
        self.assertEqual(self.call.call_count, 8)

    def test_invalid_quota_and_session_stop_without_calls(self):
        with self.assertRaisesRegex(RuntimeError, 'Nom de séance invalide'):
            self.prepare(session='../escape')
        self.cluster.config['token_limit'] = 512
        with self.assertRaisesRegex(RuntimeError, 'quota du kit'):
            self.prepare()
        self.call.assert_not_called()


if __name__ == '__main__':
    unittest.main()
