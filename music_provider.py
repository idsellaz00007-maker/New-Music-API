"""Music metadata and operator-authorized audio catalog."""
import json
import os
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen
from urllib.error import URLError


class ProviderError(Exception):
    pass


def safe_https(value):
    if not isinstance(value, str) or any(ord(c) < 33 for c in value):
        return False
    try:
        u = urlsplit(value)
        return u.scheme == 'https' and bool(u.hostname) and not u.username and not u.password
    except ValueError:
        return False


def search(query, limit=10):
    country = os.getenv('ITUNES_COUNTRY', 'US').upper()
    params = urlencode({'term': query, 'media': 'music', 'entity': 'song',
                        'limit': limit, 'country': country})
    try:
        with urlopen('https://itunes.apple.com/search?' + params, timeout=8) as response:
            payload = json.loads(response.read(2_000_000))
        rows = payload['results']
        if not isinstance(rows, list):
            raise ValueError('Invalid results')
    except (OSError, URLError, ValueError, KeyError, TypeError) as exc:
        raise ProviderError('Metadata provider unavailable') from exc
    result = []
    for row in rows:
        if not isinstance(row, dict) or not row.get('trackName'):
            continue
        result.append({'id': row.get('trackId'), 'title': row['trackName'],
                       'artist': row.get('artistName', ''), 'cover': row.get('artworkUrl100'),
                       'album': row.get('collectionName'), 'duration_ms': row.get('trackTimeMillis'),
                       'official_url': row.get('trackViewUrl'), 'source': 'iTunes',
                       'by': 'iTunes'})
    return result


def licensed_track(query):
    path = Path(__file__).with_name('catalog.json')
    try:
        entries = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(entries, list):
            raise ValueError('Invalid catalog')
    except (OSError, ValueError) as exc:
        raise ProviderError('Audio catalog unavailable') from exc
    key = query.casefold().strip()
    for row in entries:
        if not isinstance(row, dict):
            continue
        title, artist = str(row.get('title', '')), str(row.get('artist', ''))
        if key in {str(row.get('id', '')).casefold(), title.casefold(), (title + ' ' + artist).casefold()}:
            if row.get('authorized') is True and safe_https(row.get('audio_url')):
                return row
    return None
