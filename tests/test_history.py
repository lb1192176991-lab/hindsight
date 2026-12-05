import datetime
import os
import unittest
from unittest.mock import patch

from pyhindsight.browsers.chrome import Chrome


class TestGetHistory(unittest.TestCase):

    def test_get_history(self):

        test_config = [
            {'version':  [1], 'record_count': 46, 'wikipedia_record': 7, 'wikipedia_timestamp': datetime.datetime(2013, 6, 5, 4, 28, 55, 498622, tzinfo=datetime.timezone.utc)},
            {'version': [10], 'record_count': 84, 'wikipedia_record': 7, 'wikipedia_timestamp': datetime.datetime(2013, 6, 27, 4, 23, 14, 176756, tzinfo=datetime.timezone.utc)},
            {'version': [20], 'record_count': 58, 'wikipedia_record': 7, 'wikipedia_timestamp': datetime.datetime(2013, 6, 30, 21, 26, 13, 162177, tzinfo=datetime.timezone.utc)},
            {'version': [30], 'record_count': 46, 'wikipedia_record': 4, 'wikipedia_timestamp': datetime.datetime(2013, 10, 2, 23, 15, 13, 326712, tzinfo=datetime.timezone.utc)},
            {'version': [60], 'record_count': 61, 'wikipedia_record': 5, 'wikipedia_timestamp': datetime.datetime(2017, 8, 5, 22, 6, 56, 507863, tzinfo=datetime.timezone.utc)}
        ]

        for config in test_config:
            with self.subTest(config):
                test_instance = Chrome(os.path.join('tests', 'fixtures', 'profiles', '{:02d}'.format(config['version'][0])), version=config['version'], no_copy=True)

                test_instance.get_history(test_instance.profile_path, 'History', test_instance.version, 'url')

                # Total number of records parsed; make sure we aren't dropping/adding any
                self.assertEqual(len(test_instance.parsed_artifacts), config['record_count'])

                # Wikipedia Computer Forensics page record; make sure it parses as expected
                self.assertIn(test_instance.parsed_artifacts[config['wikipedia_record']].url,
                              ['http://en.wikipedia.org/wiki/Computer_forensics', 'https://en.wikipedia.org/wiki/Computer_forensics'])

                self.assertEqual(test_instance.parsed_artifacts[config['wikipedia_record']].timestamp, config['wikipedia_timestamp'])


class _FakeCursor:
    """A cursor over plain dict rows: get_history only calls row.get() on them."""

    def __init__(self, rows):
        self._rows = rows

    def __iter__(self):
        return iter(self._rows)


class TestContextIdNormalization(unittest.TestCase):
    """Chrome stores -1 in tab_id/window_id when there was no valid session ID.

    None of the test corpus profiles contains such a row, so the rows are
    injected through a fake cursor instead of a fixture database.
    """

    PROFILE = os.path.join('tests', 'fixtures', 'profiles', '01')

    def _row(self, **overrides):
        row = {
            'visit_id': 1,
            'url': 'https://example.com/',
            'title': 'Example',
            'visit_time': 1300000000000000,
            'last_visit_time': None,
            'visit_count': 1,
            'typed_count': 0,
            'from_visit': None,
            'transition': 1,
            'hidden': 0,
            'favicon_id': None,
            'is_indexed': None,
            'visit_duration': None,
            'source': None,
            'is_known_to_sync': None,
            'originator_cache_guid': None,
            'opener_visit': None,
            'response_code': None,
            'tab_id': None,
            'window_id': None,
            'categories': None,
            'entities': None,
            'cluster_str': None,
        }
        row.update(overrides)
        return row

    def _run_get_history(self, rows):
        chrome = Chrome(self.PROFILE, version=[107], no_copy=True,
                        timezone=datetime.timezone.utc)
        with patch.object(Chrome, '_execute_compatible_query') as fake_query:
            fake_query.return_value.__enter__.return_value = _FakeCursor(rows)
            fake_query.return_value.__exit__.return_value = False
            count = chrome.get_history(self.PROFILE, 'History', [107], 'url')
        return chrome.parsed_artifacts, count

    def test_negative_one_session_ids_are_unset(self):
        artifacts, count = self._run_get_history([self._row(tab_id=-1, window_id=-1)])
        self.assertEqual(count, 1)
        self.assertIsNone(artifacts[-1].tab_id)
        self.assertIsNone(artifacts[-1].window_id)

    def test_valid_session_ids_are_kept(self):
        artifacts, count = self._run_get_history([self._row(tab_id=4, window_id=2)])
        self.assertEqual(count, 1)
        self.assertEqual(artifacts[-1].tab_id, 4)
        self.assertEqual(artifacts[-1].window_id, 2)

    def test_absent_session_ids_stay_none(self):
        artifacts, count = self._run_get_history([self._row()])
        self.assertEqual(count, 1)
        self.assertIsNone(artifacts[-1].tab_id)
        self.assertIsNone(artifacts[-1].window_id)


if __name__ == '__main__':
    unittest.main()
