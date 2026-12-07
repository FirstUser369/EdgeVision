# EdgeVision

A single-camera proof of concept for missing-cap inspection on a bottling line. The local operations console displays the inspection feed, counting gate, defect totals, latency and delivery queue. The app supports a deterministic synthetic conveyor and has a Roboflow Inference SDK adapter for video and webcams.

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

## Project evidence

See [benchmark evidence](BENCHMARKS.md), [architecture](ARCHITECTURE.md), [known limitations](KNOWN_ISSUES.md), and the [customer pilot brief](CUSTOMER_POC.md).
