# Classification engine

The current engine is deterministic and local. It does not call an LLM. Each finding includes a detector identifier, version, evidence references and an assessment. `supported` means the trace contains the cited structural marker or exact recorded mismatch; it does not establish external ground truth.

Each of the fourteen MAST codes has at least one narrow deterministic trigger. Some are event-pattern rules; others require explicit structured metadata such as `taskSpecViolation`, `correctionIgnored`, or `terminatedBeforeCompletion`. A coverage test verifies that every registered code can be emitted. This does not mean broad natural-language detection is complete: a trace without the expected structured signal may produce no finding even when the failure occurred.

Recognized structured metadata keys are:

| Key                                      | Meaning                                              |
| ---------------------------------------- | ---------------------------------------------------- |
| `taskSpecViolation`, `roleSpecViolation` | Explicit trace-provided violation markers            |
| `missingContextEventIds`                 | Earlier context references recorded as unavailable   |
| `terminationConditionMet`                | Whether the explicit termination condition was met   |
| `conversationResetDespiteContinuity`     | Reset despite a recorded continuity requirement      |
| `actedOnUnresolvedAmbiguity`             | Action recorded while ambiguity remains open         |
| `requestedTaskId`, `executedTaskId`      | Task identifiers compared for derailment             |
| `requiredFacts`, `providedFacts`         | Handoff completeness; omission does not prove intent |
| `correctionIgnored`                      | Explicit correction-ignored marker                   |
| `declaredDecision`, `actionTaken`        | Structured decision/action comparison                |
| `terminatedBeforeCompletion`             | Explicit premature-termination marker                |

Trace-provided markers are not independently audited. Natural-language implication, semantic claim lineage, general-purpose detectors, semantic reconciliation, and automatic causal attribution remain out of scope for this version. See [limitations](limitations.md).
