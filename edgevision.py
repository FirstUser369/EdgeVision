"""Single-camera conveyor inspection with a durable REST outbox."""
import argparse
import json
import math
import os
from pathlib import Path
import sqlite3
import statistics
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from uuid import uuid4

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY, created REAL NOT NULL, mode TEXT NOT NULL,
    camera TEXT NOT NULL, line TEXT NOT NULL, outcome TEXT NOT NULL,
    confidence REAL NOT NULL, delivered INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS health (
    key TEXT PRIMARY KEY, value TEXT NOT NULL
);
"""


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


class Inspector:
    def __init__(self, db, mode, camera, line, threshold, gate, grace=4, radius=70):
        self.db = db
        self.mode, self.camera, self.line = mode, camera, line
        self.threshold, self.gate = threshold, gate
        self.grace, self.radius = grace, radius
        self.tracks = {}
        self.frame = 0

    def process(self, detections):
        self.frame += 1
        self.tracks = {
            key: track for key, track in self.tracks.items()
            if self.frame - track['seen'] <= self.grace
        }
        objects = [d for d in detections if d['class'] == 'bottle' and d['confidence'] >= self.threshold]
        defects = [
            d for d in detections
            if d['class'] in {'missing_cap', 'cap missing'} and d['confidence'] >= self.threshold
        ]
        candidates = []
        for index, obj in enumerate(objects):
            for key, track in self.tracks.items():
                distance = math.hypot(obj['x'] - track['x'], obj['y'] - track['y'])
                if distance <= self.radius:
                    candidates.append((distance, index, key))
        matched = {}
        used = set()
        for _, index, key in sorted(candidates):
            if index not in matched and key not in used:
                matched[index] = key
                used.add(key)

        events = []
        for index, obj in enumerate(objects):
            x, y = obj['x'], obj['y']
            key = matched.get(index, uuid4().hex)
            previous = self.tracks.get(key, {})
            scores = [
                d['confidence'] for d in defects
                if abs(d['x'] - x) <= obj['width'] / 2
                and y - obj['height'] * 0.7 <= d['y'] <= y
            ]
            defect_score = max([previous.get('defect_score', 0), *scores])
            counted = previous.get('counted', False)
            if not counted and previous.get('x', x) < self.gate <= x:
                events.append((
                    key, time.time(), self.mode, self.camera, self.line,
                    'missing_cap' if defect_score else 'pass', defect_score or obj['confidence'],
                ))
                counted = True
            self.tracks[key] = dict(x=x, y=y, seen=self.frame, defect_score=defect_score, counted=counted)
        with self.db:
            self.db.executemany(
                'INSERT OR IGNORE INTO events (id,created,mode,camera,line,outcome,confidence) VALUES (?,?,?,?,?,?,?)',
                events,
            )
        return len(events)


def deliver_one(db, url, token=None):
    event = db.execute('SELECT * FROM events WHERE delivered=0 ORDER BY created LIMIT 1').fetchone()
    if event is None:
        return 'empty'
    payload = dict(event)
    del payload['delivered']
    headers = {'Content-Type': 'application/json', 'Idempotency-Key': event['id']}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    request = Request(url, json.dumps(payload).encode(), headers=headers, method='POST')
    try:
        with urlopen(request, timeout=2) as response:
            if not 200 <= response.status < 300:
                return 'retry'
    except (URLError, TimeoutError):
        return 'retry'
    with db:
        db.execute('UPDATE events SET delivered=1 WHERE id=?', (event['id'],))
    return 'delivered'


def record_status(db, component, status):
    with db:
        db.execute('REPLACE INTO health VALUES (?,?)', (component, json.dumps(dict(status=status, updated=time.time()))))


def fixture_frames():
    for product in range(8):
        for x in range(80, 541, 20):
            bottle = dict(x=x, y=145, width=62, height=176, confidence=.96)
            yield [
                dict(bottle, **{'class': 'bottle'}),
                *([dict(bottle, y=63, confidence=.92, **{'class': 'missing_cap'})] if product % 3 == 0 else []),
            ]
        for _ in range(5):
            yield []


def process_frame(inspector, detections, latency_ms, seconds, source, image_path=None):
    count = inspector.process(detections)
    snapshot = dict(
        detections=detections, latency_ms=latency_ms, processing_fps=round(1 / max(seconds, .000001), 2),
        mode=inspector.mode, source=source, image=image_path, updated=time.time(),
        threshold=inspector.threshold, gate=inspector.gate,
    )
    with inspector.db:
        inspector.db.execute('REPLACE INTO health VALUES (?,?)', ('pipeline', json.dumps(snapshot)))
    return count


def run(args):
    db = connect(args.db)
    inspector = Inspector(db, 'roboflow' if args.source else 'simulation', args.camera, args.line, args.threshold, args.gate)
    started = time.perf_counter()
    latencies = []
    count = frames = 0
    if args.source:
        from inference_sdk import InferenceConfiguration, InferenceHTTPClient
        from inference_sdk.http.errors import HTTPClientError
        from requests import RequestException
        import cv2

        key = os.environ.get('ROBOFLOW_API_KEY')
        if not key:
            raise SystemExit('Set ROBOFLOW_API_KEY in the shell for the configured model.')
        client = InferenceHTTPClient(api_url=args.inference_url, api_key=key).configure(
            InferenceConfiguration(api_key_transport='header')
        )
        cap = cv2.VideoCapture(int(args.source) if args.source.isdecimal() else args.source)
        if not cap.isOpened():
            raise SystemExit('Unable to open video source.')
        latest = Path(args.db).resolve().with_suffix('.jpg')
        try:
            while not args.limit or frames < args.limit:
                tick = time.perf_counter()
                ok, frame = cap.read()
                if not ok:
                    break
                frame = cv2.resize(frame, (640, 360))
                infer_start = time.perf_counter()
                try:
                    result = client.infer(frame, model_id=args.model)
                except (HTTPClientError, RequestException) as exc:
                    record_status(db, 'inference', type(exc).__name__)
                    time.sleep(1)
                    frames += 1
                    continue
                record_status(db, 'inference', 'responding')
                ms = (time.perf_counter() - infer_start) * 1000
                latencies.append(ms)
                staging = latest.with_suffix('.tmp.jpg')
                if cv2.imwrite(str(staging), frame):
                    staging.replace(latest)
                count += process_frame(inspector, result['predictions'], ms, time.perf_counter() - tick, 'video', str(latest))
                frames += 1
        finally:
            cap.release()
    else:
        for detections in fixture_frames():
            if args.limit and frames >= args.limit:
                break
            tick = time.perf_counter()
            count += process_frame(inspector, detections, None, time.perf_counter() - tick, 'synthetic conveyor')
            frames += 1
            if args.interval:
                time.sleep(args.interval)
    elapsed = time.perf_counter() - started
    print(json.dumps(dict(
        mode=inspector.mode, frames=frames, events=count, wall_seconds=round(elapsed, 3),
        wall_fps=round(frames / elapsed, 2), inference_samples=len(latencies),
        client_p50_ms=round(statistics.median(latencies), 2) if latencies else None,
        client_p95_ms=round(sorted(latencies)[math.ceil(.95 * len(latencies)) - 1], 2) if latencies else None,
    ), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='edgevision.db')
    parser.add_argument('--source', help='Video file or webcam index. Omit for synthetic detections.')
    parser.add_argument('--model', default='khanh-pham-duc/bottle-defect-detection-h9zou-instant-1')
    parser.add_argument('--inference-url', default='http://127.0.0.1:9001')
    parser.add_argument('--camera', default='camera-01')
    parser.add_argument('--line', default='line-01')
    parser.add_argument('--gate', type=int, default=320)
    parser.add_argument('--threshold', type=float, default=.5)
    parser.add_argument('--limit', type=int, default=0)
    parser.add_argument('--interval', type=float, default=0)
    parser.add_argument('--sink', help='Run only the persistent REST delivery worker.')
    args = parser.parse_args()
    if args.sink:
        db = connect(args.db)
        while True:
            status = deliver_one(db, args.sink, os.environ.get('EDGEVISION_SINK_TOKEN'))
            record_status(db, 'delivery', status)
            if status != 'delivered':
                time.sleep(2)
    else:
        run(args)
