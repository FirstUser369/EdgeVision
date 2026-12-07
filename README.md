# EdgeVision

A single-camera proof of concept for missing-cap inspection on a bottling line. The local operations console displays the inspection feed, counting gate, defect totals, latency and delivery queue. The app supports a deterministic synthetic conveyor and has a Roboflow Inference SDK adapter for video files, webcams and RTSP streams.

## Run the simulation

Python 3.12 was used for verification. Start these commands in two terminals from the project directory.

```bash
python dashboard.py --db demo.db
python edgevision.py --db demo.db --interval .055
```

Open http://127.0.0.1:8080. Use a fresh database name to reset the totals for a new demo. One complete synthetic run has eight bottles and three missing caps. The simulation supplies detections directly.

## Connect Roboflow

Install dependencies in a virtual environment with `python -m pip install -r requirements.txt`. Set `ROBOFLOW_API_KEY` in the environment using your secret manager or terminal. For local testing start a supported [Roboflow Inference server](https://inference.roboflow.com/quickstart/roboflow_ecosystem/) and verify the model is available there. For a hosted smoke test, after approving any applicable usage, pass `--inference-url https://serverless.roboflow.com`. The adapter assumes the selected model returns bottle and missing-cap boxes in the documented SDK detection schema.

```bash
python edgevision.py --db live.db --source line.mp4 --limit 120
python dashboard.py --db live.db
```

Webcam index 0 is accepted as `--source 0`. The image is resized to 640×360 and the default vertical gate is at x=320. Adjust `--gate`, `--threshold` and `--model` for the feed. Only left-to-right crossings count. To deliver events, run `python edgevision.py --db live.db --sink https://receiver.example/inspections` with an optional `EDGEVISION_SINK_TOKEN`. The receiver must deduplicate by the Idempotency-Key header.

`python -m unittest -v` runs the local application tests. See BENCHMARKS.md for measurements and limitations.

## Dataset attribution

Baseline candidate: [Bottle Defect Detection by khanh-pham-duc](https://universe.roboflow.com/khanh-pham-duc/bottle-defect-detection-h9zou), Roboflow Universe, CC BY 4.0. No dataset images or weights are packaged. Verify terms for the chosen model artifact and runtime before distributing them.

## Demo a camera outage

With the dashboard pointed at a fresh database, run:

```bash
python edgevision.py --db recovery.db --demo-outage --interval .055 --retry-delay 1
```

The synthetic feed drops after the first bottle crosses, one reopen attempt
fails, and the feed then resumes with that bottle still downstream. The
dashboard shows the camera state and the elapsed time from the first detected
failure to the first recovered frame. The expected totals are eight inspections
and three missing caps. The synthetic demo does not require a Roboflow key.

For a webcam, use `--source 0`. For RTSP, pass a camera URL to `--source`.
Live sources reopen after read failure and retry at the configured interval.
Recorded files stop at EOF. After reconnecting, the tracker requires a new
upstream observation before counting a crossing. Product movements during an
outage cannot be recovered from the camera feed.
