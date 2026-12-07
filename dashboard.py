"""Serve the local operations console and read-only inspection snapshot."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from edgevision import connect


class Dashboard(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_bytes('text/html; charset=utf-8', Path(__file__).with_name('dashboard.html').read_bytes())
        elif self.path == '/snapshot':
            with connect(self.server.db) as db:
                health = {row['key']: json.loads(row['value']) for row in db.execute('SELECT * FROM health')}
                mode = health.get('pipeline', {}).get('mode', 'simulation')
                events = db.execute('SELECT * FROM events WHERE mode=? ORDER BY created DESC LIMIT 20', (mode,)).fetchall()
                totals = db.execute('''
                    SELECT COUNT(*) AS inspected, SUM(outcome='missing_cap') AS rejected,
                           SUM(delivered=0) AS queued
                    FROM events WHERE mode=?
                ''', (mode,)).fetchone()
            payload = dict(health=health, events=[dict(row) for row in events], totals=dict(totals))
            self.send_bytes('application/json', json.dumps(payload).encode())
        elif self.path == '/frame.jpg':
            path = Path(self.server.db).resolve().with_suffix('.jpg')
            if path.is_file():
                self.send_bytes('image/jpeg', path.read_bytes())
            else:
                self.send_error(404)
        else:
            self.send_error(404)

    def send_bytes(self, media_type, data):
        self.send_response(200)
        self.send_header('Content-Type', media_type)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='edgevision.db')
    parser.add_argument('--port', type=int, default=8080)
    args = parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1', args.port), Dashboard) as server:
        server.db = args.db
        server.serve_forever()
