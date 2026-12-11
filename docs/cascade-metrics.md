# Cascade metrics

This prototype does not infer error propagation from event order or a dependency edge. It computes cascade metrics only from explicit per-event annotations under `metadata.cascade`.

```json
{
  "metadata": {
    "cascade": {
      "introducesError": true
    }
  }
}
```

A subsequent annotated event can include `errorOriginEventId` and `propagatesFromEventId`. `detectsErrorOriginIds`, `recoversErrorOriginIds` with `recoveryVerified: true`, and `reachesOutcomeOriginIds` provide explicit detection, containment, and outcome markers. The canonical field shape is in [the trace schema](../schemas/trace-event.schema.json).

The report calculates radius in explicit propagation hops, distinct affected events, distinct affected agents, affected message/handoff events, propagation ratio against dependency-reachable events, detection and containment delays when both timestamps include time zones, and an outcome exposure marker. It omits time metrics when the timestamp evidence is insufficient. Propagation annotation records are shown as observed trace annotations, but `annotationVerified` is false: Cascade does not independently establish that an annotation is correct. An annotation that continues past a recorded verified recovery is reported as a diagnostic and excluded from the propagation graph.
