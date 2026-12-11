"""Independently worded MAST taxonomy registry."""
MAST = [
 {"code":"1.1","label":"Disobey task specification","category":"System design","evidence":"Recorded output conflicts with an explicit task requirement.","intervention":"Validate output against the recorded task contract."},
 {"code":"1.2","label":"Disobey role specification","category":"System design","evidence":"An explicit role constraint and an observable action conflict.","intervention":"Enforce role permissions at the handoff boundary."},
 {"code":"1.3","label":"Step repetition","category":"System design","evidence":"Equivalent actions recur without an intervening state change.","intervention":"Add idempotency checks and a bounded retry policy."},
 {"code":"1.4","label":"Loss of conversation history","category":"System design","evidence":"A later event records required earlier context as unavailable.","intervention":"Carry versioned context references across turns."},
 {"code":"1.5","label":"Unaware of termination conditions","category":"System design","evidence":"Work continues after an explicit recorded completion condition.","intervention":"Propagate completion state to every delegated worker."},
 {"code":"2.1","label":"Conversation reset","category":"Inter-agent misalignment","evidence":"A handoff starts a new context despite a recorded continuity requirement.","intervention":"Pass a compact, provenance-preserving handoff summary."},
 {"code":"2.2","label":"Fail to ask for clarification","category":"Inter-agent misalignment","evidence":"An explicit unresolved ambiguity is acted on without clarification.","intervention":"Gate consequential actions on ambiguity resolution."},
 {"code":"2.3","label":"Task derailment","category":"Inter-agent misalignment","evidence":"Recorded work diverges from the active task without a documented change.","intervention":"Recheck task alignment at delegation boundaries."},
 {"code":"2.4","label":"Information withholding","category":"Inter-agent misalignment","evidence":"A relevant known fact is explicitly omitted from a required handoff.","intervention":"Require handoffs to include cited decision-relevant facts."},
 {"code":"2.5","label":"Ignored other agent's input","category":"Inter-agent misalignment","evidence":"An explicit correction is followed by continued use of the corrected claim.","intervention":"Require acknowledgment or a reasoned rejection of corrections."},
 {"code":"2.6","label":"Reasoning-action mismatch","category":"Inter-agent misalignment","evidence":"A declared decision conflicts with the subsequent recorded action.","intervention":"Validate actions against the agent's recorded decision."},
 {"code":"3.1","label":"Premature termination","category":"Task verification","evidence":"Execution terminates while an explicit required condition remains unmet.","intervention":"Make completion conditional on recorded acceptance criteria."},
 {"code":"3.2","label":"No or incomplete verification","category":"Task verification","evidence":"A terminal success is recorded without a required verification event.","intervention":"Require independent checks for critical outcomes."},
 {"code":"3.3","label":"Incorrect verification","category":"Task verification","evidence":"A verification event reports success despite a recorded failed check.","intervention":"Bind verification outcomes to the checked artifact and result."},
]
BY_CODE = {x["code"]:x for x in MAST}
