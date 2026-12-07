# Benchmark evidence

Environment: Linux x86_64, Python 3.12.16, Inference SDK 1.10.0, OpenCV 4.12.0.88. Docker absent. There were no measured Mac or Jetson results.

| Check | Observed result |
|---|---|
| Synthetic conveyor | 232 generated frames, eight unique inspections, three simulated rejects |
| REST failure and restart | Local receiver returned 503, then 200 after database reopen with the same event key |
| Model inference timing | Zero samples. No model latency, FPS, precision or recall claimed. |

Repeat the application check with `python -m unittest -v` and run `python edgevision.py --db fresh.db` for wall-clock instrumentation. The simulated loop bypasses image decoding and inference. Its throughput should not be used for capacity estimates.

For the real baseline, fix the artifact and runtime versions and record CPU/GPU, input resolution, stream count, temperature and power mode. Compare cold startup and warmed runs with a fixed clip. Report client round-trip P50/P95 from the CLI and measure per-stage timing, CPU and RSS separately. Use group-split labels for class precision/recall, F1 and mAP, and independently annotated crossing counts for missed and duplicate events. Record time from fault injection to first valid event after recovery. Record misses and failed frames alongside any throughput figure.


## Recovery verification

- An injected outage exercised the shared capture reconnect loop, including
  a failed reopen attempt. The fixture processed 232 frames and retained
  eight unique inspections and three rejects after reconnecting.
- The dashboard snapshot test verified camera recovery status and a positive
  recovery duration. The timer covers detected failure to first recovered
  frame and includes the configured retry delay.
- A smoke test sent three frames from a generated MP4 through OpenCV and the
  installed Roboflow SDK to a local HTTP test server. Fixture predictions
  generated one crossing. These results verify the adapter and event path.
  They do not measure real model accuracy or latency.
