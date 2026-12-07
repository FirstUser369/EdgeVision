from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import unittest
from urllib.request import urlopen

from dashboard import Dashboard
from edgevision import Inspector, connect, deliver_one, fixture_frames, process_frame


@contextmanager
def serve(handler, **settings):
    with HTTPServer(('127.0.0.1', 0), handler) as server:
        for key, value in settings.items():
            setattr(server, key, value)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            thread.join()


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.received.append((self.headers['Idempotency-Key'], data))
        self.send_response(200 if self.server.available else 503)
        self.end_headers()
        self.server.available = True


class InspectionTests(unittest.TestCase):
    def test_simulated_conveyor_and_dashboard_api(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / 'test.db'
            db = connect(path)
            inspector = Inspector(db, 'simulation', 'cam', 'line', .5, 320)
            for detections in fixture_frames():
                process_frame(inspector, detections, None, .02, 'synthetic conveyor')
            with serve(Dashboard, db=path) as url, urlopen(url + '/snapshot') as response:
                snapshot = json.load(response)
                self.assertEqual(snapshot['totals'], {'inspected': 8, 'rejected': 3, 'queued': 8})
                self.assertEqual(len({e['id'] for e in snapshot['events']}), 8)
                self.assertIsNone(snapshot['health']['pipeline']['latency_ms'])
            db.close()

    def test_outbox_survives_restart_and_retries_same_event(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / 'test.db'
            db = connect(path)
            inspector = Inspector(db, 'simulation', 'cam', 'line', .5, 320)
            for detections in list(fixture_frames())[:18]:
                inspector.process(detections)
            received = []
            with serve(Receiver, available=False, received=received) as url:
                self.assertEqual(deliver_one(db, url), 'retry')
                db.close()
                db = connect(path)
                self.assertEqual(deliver_one(db, url), 'delivered')
                self.assertEqual(deliver_one(db, url), 'empty')
                self.assertEqual(received[0], received[1])
            db.close()


if __name__ == '__main__':
    unittest.main()
