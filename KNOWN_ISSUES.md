# Known issues

- Real model predictions and local inference remain unverified. The Instant model's availability on a local server must be confirmed.
- The fixture is deliberately simple. Centroid association can swap adjacent bottles, miss large jumps, or duplicate an identity after long occlusion. The gate logic only recognizes left-to-right motion. An apparent pass means no missing-cap evidence was associated before crossing. Before any physical rejection decision, add positive cap verification and an unknown/manual-review state.
- Video end and camera interruption currently both stop capture. There is no capture reconnect loop or bounded SDK request timeout in this version. The frame displayed and its overlays can be from adjacent frames during rapid refresh.
- The local dashboard has no user authentication and is bound to loopback. Site deployment needs authenticated access, endpoint TLS, retention limits and disk alerts.
- A REST receiver must deduplicate repeated keys. A 2xx confirms delivery at the HTTP boundary only. A persistent failure at the head of the queue delays later events.
- No production Workflows, model training, class-distribution audit, hardware run, recorded demo or public release has been completed.
