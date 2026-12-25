#!/usr/bin/env python3
import os
from urllib.parse import quote, urlencode, urlsplit
from flask import Flask, jsonify, request, redirect
from werkzeug.exceptions import HTTPException, BadRequest
import music_provider as music

app = Flask(__name__)


def error(code, message):
    return jsonify(error=message, status=code), code


@app.errorhandler(HTTPException)
def http_error(exc):
    return error(exc.code, exc.description)


@app.errorhandler(music.ProviderError)
def provider_error(exc):
    return error(502, str(exc))


@app.errorhandler(500)
def internal_error(exc):
    return error(500, 'Internal server error')


@app.after_request
def headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    # Set to your website origin if browser access is needed. Native apps need no CORS.
    origin = os.getenv('CORS_ORIGIN')
    if origin and request.headers.get('Origin') == origin:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers.add('Vary', 'Origin')
    return response


def query():
    value = request.args.get('q', '').strip()
    if not value or len(value) > 200:
        raise BadRequest('Provide q with 1–200 characters.')
    return value



def text_query():
    value = query()
    if value.lower().startswith(('http://', 'https://')):
        raise BadRequest('Use a song title or artist name, not a URL, for metadata search.')
    return value


@app.get('/')
def home():
    return jsonify(service='New-music API', status='ok', version='2.0', endpoints={
        'health': '/health', 'info': '/info?q=Tum%20Hi%20Ho',
        'search': '/search?q=Tum%20Hi%20Ho&limit=10',
        'spotify': '/spotify?q=Tum%20Hi%20Ho', 'youtube': '/youtube?q=Tum%20Hi%20Ho',
        'stream': '/stream?q=YOUR_LICENSED_TRACK_ID'},
        note='Spotify and YouTube routes open official pages; stream requires an authorized catalog entry.')


@app.get('/health')
def health():
    return jsonify(status='ok', service='New-music API')


@app.get('/search')
def search():
    q = text_query()
    try:
        limit = int(request.args.get('limit', '10'))
    except ValueError:
        return error(400, 'limit must be an integer from 1 to 25')
    if not 1 <= limit <= 25:
        return error(400, 'limit must be from 1 to 25')
    rows = music.search(q, limit)
    return jsonify(query=q, count=len(rows), results=rows)


@app.get('/info')
def info():
    q = text_query()
    rows = music.search(q, 1)
    if not rows:
        return error(404, 'No song found')
    return jsonify(rows[0])


def official_url(service, q):
    if q.lower().startswith(('http://', 'https://')):
        if not music.safe_https(q):
            raise BadRequest('Provide a valid HTTPS link')
        u = urlsplit(q)
        allowed = {'spotify': {'open.spotify.com'},
                   'youtube': {'www.youtube.com', 'youtube.com', 'm.youtube.com', 'youtu.be', 'music.youtube.com'}}
        try:
            port = u.port
        except ValueError as exc:
            raise BadRequest('Invalid URL port') from exc
        if u.hostname not in allowed[service] or port not in (None, 443):
            raise BadRequest('Provide an official service link or song name')
        return q
    if service == 'spotify':
        return 'https://open.spotify.com/search/' + quote(q, safe='')
    return 'https://www.youtube.com/results?' + urlencode({'search_query': q})


@app.get('/spotify')
def spotify():
    return redirect(official_url('spotify', query()), code=302)


@app.get('/youtube')
def youtube():
    return redirect(official_url('youtube', query()), code=302)


@app.get('/stream')
def stream():
    track = music.licensed_track(query())
    if not track:
        return error(404, 'No authorized audio found in the local catalog')
    return redirect(track['audio_url'], code=307)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '9292')), debug=False)
