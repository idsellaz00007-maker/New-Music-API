import unittest
from unittest.mock import patch
from app import app
import music_provider as m


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_health(self):
        self.assertEqual(self.client.get('/health').status_code, 200)

    def test_invalid(self):
        self.assertEqual(self.client.get('/info').status_code, 400)
        self.assertEqual(self.client.get('/search?q=x&limit=0').status_code, 400)
        self.assertEqual(self.client.get('/info?q=https://example.com').status_code, 400)

    def test_info(self):
        with patch.object(m, 'search', return_value=[{'title':'Song'}]):
            self.assertEqual(self.client.get('/info?q=x').json['title'], 'Song')
        with patch.object(m, 'search', return_value=[]):
            self.assertEqual(self.client.get('/info?q=x').status_code, 404)
        with patch.object(m, 'search', side_effect=m.ProviderError('unavailable')):
            self.assertEqual(self.client.get('/info?q=x').status_code, 502)

    def test_links(self):
        self.assertEqual(self.client.get('/spotify?q=Song').status_code, 302)
        self.assertEqual(self.client.get('/youtube?q=https://example.com').status_code, 400)
        self.assertEqual(self.client.get('/youtube?q=https://youtube.com:bad/').status_code, 400)

    def test_stream(self):
        self.assertEqual(self.client.get('/stream?q=nonexistent').status_code, 404)
        with patch.object(m, 'licensed_track', return_value={'audio_url':'https://example.com/a.mp3'}):
            self.assertEqual(self.client.get('/stream?q=x').status_code, 307)
