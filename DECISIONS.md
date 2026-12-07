# Design decisions

- Missing cap is the only reject category for the first line. It gives one visible, operationally meaningful defect to verify. The public 84-image candidate lists five classes and a published model. The alternative Universe water-bottle project has 547 images and additional defects but lists zero trained models. Prefer the existing baseline for access and speed. Confirm its boxes and split before treating it as evidence.
- Use a narrow, fixed camera view for the first conveyor. Collect timestamped clips with lighting, speed, cap color and occlusion variability. Split by recording run and annotate bottle and missing-cap boxes consistently.
- Use Python, OpenCV, Inference SDK, SQLite, REST and a small local web console. Evaluate Workflows once the data contract is verified. Evaluate RF-DETR after assessing the existing baseline and the business cost of its errors. Evaluate Supervision or a stronger tracker when adjacent objects or occlusion break centroid tracking.
- Use one stable REST idempotency key per event. Queue persistence is local; enterprise ingestion and authentication need a separate acceptance test.
