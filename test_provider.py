import json
import unittest
from io import BytesIO
from unittest.mock import patch
import music_provider as m


class ProviderTests(unittest.TestCase):
    def test_search_mapping(self):
        with patch.object(m, 'urlopen', return_value=BytesIO(json.dumps({'results': [{'trackName': 'Song', 'artistName': 'Artist', 'trackId': 5}]}).encode())):
            self.assertEqual(m.search('a & b', 1)[0]['title'], 'Song')

    def test_provider_error(self):
        with patch.object(m, 'urlopen', side_effect=OSError('network')):
            with self.assertRaises(m.ProviderError):
                m.search('x')

    def test_empty_catalog(self):
        self.assertIsNone(m.licensed_track('nonexistent'))

    def test_catalog_authorization(self):
        with patch.object(m.Path, 'read_text', return_value=json.dumps([{'id':'a','authorized':True,'audio_url':'https://example.com/a.mp3'},{'id':'b','authorized':False,'audio_url':'https://example.com/b.mp3'}])):
            self.assertEqual(m.licensed_track('a')['id'], 'a')
            self.assertIsNone(m.licensed_track('b'))

    def test_url_validation(self):
        self.assertFalse(m.safe_https('https://user@host/a'))
        self.assertFalse(m.safe_https('http://example.com/a'))
        self.assertTrue(m.safe_https('https://example.com/a'))
