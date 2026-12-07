# Customer pilot brief

Inspect a single SKU at a fixed point after capping. Start in shadow mode with operators confirming outcomes. Tie each decision to the line and time. The plant continues to own disposition and any physical actuation.

| Discovery area | Questions and acceptance evidence |
|---|---|
| Business | What is the cost of an escaped missing cap, a false reject and downtime? Who owns stop/go decisions? |
| Camera and lighting | What is the field of view, motion blur, exposure and line speed at peak? Sample both shifts and normal changeovers. |
| Data | Do operators have defect examples by SKU, cap finish and shift? Group clips by production run to prevent near-duplicate leakage. |
| Pilot success | Jointly agree defect recall, false rejection, unique counting error, end-to-end P95 latency, outage recovery and event delivery. Measure each on held-out footage before suggesting a pilot decision. |
| IT and operations | Where can frames persist, how long, and who can view them? What does the network permit? Validate outbound-only authenticated delivery, least privilege and audit logs. |
| Rollout | Start with one line and a reversible shadow install. Soak-test at peak. Add lines one at a time and remeasure per-SKU drift, memory, thermals and queue age. |

## Troubleshooting and readiness

Check camera timestamps and decode before inferring a model outage. Check the server with a known image, then verify input dimensions and thresholds. For integration issues, check oldest queued event age, receiver response and credential scope. Before rollout require evidence for valid reconnect, offline startup, disk alerts, fail-safe response, receiver dedupe, version rollback and operator training.

| Risk | Response |
|---|---|
| Glare, cap color or lighting drift | Lock exposure where practical and benchmark across normal changes. |
| Occlusion and adjacent bottles | Inspect recorded crossings, increase separation or move the camera, then evaluate a stronger tracker. |
| Internet or ERP unavailable | Retain local events, alert on age, replay with a stable key. |
| Wrong automated reject | Keep the pilot in shadow mode and require positive cap evidence or an unknown state. |
