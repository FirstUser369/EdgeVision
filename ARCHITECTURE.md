# EdgeVision architecture

```mermaid
flowchart LR
    Camera["Recorded video or webcam"] --> Inference["Roboflow Inference server"]
    Inference --> Inspection["Tracking and crossing gate"]
    Inspection --> Outbox["SQLite events and health"]
    Outbox --> Console["Operations console"]
    Outbox --> Receiver["REST worker and receiver"]
```

The Python worker resizes frames, associates detections by centroid distance, accumulates cap-defect evidence and records one decision on crossing. SQLite keeps integration failures out of the frame-processing loop. The REST worker sends a stable identifier and marks sent only after a 2xx. The receiver owns deduplication. In production each camera needs a separate capture actor and the receiver should expose queue-age alerts and idempotency retention. Prefer edge when privacy, line latency and WAN instability dominate. Prefer hosted inference for rapid validation and centralized operations if network, privacy and cost allow. Validate the exact model's offline start and renewal behavior before deployment. Use an industrial PC or Jetson-class device only after measuring frame rate, power, thermals and memory with representative streams and the vendor-supported runtime.
