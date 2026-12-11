export type TraceEvent = {
  eventId: string;
  stepIndex: number;
  agentId: string;
  agentName: string;
  eventType: string;
  status: string;
  timestamp?: string | null;
  output?: unknown;
};

export type Evidence = { eventId: string; sourceLine?: number | null; excerpt: string };
export type Finding = { findingId: string; mastCode: string; label: string; assessment: string; explanation: string; eventIds: string[]; evidence: Evidence[] };
export type TraceReport = {
  traceId: string;
  analysisVersion?: string;
  generatedAt: string;
  summary: { eventCount: number; agentCount: number; findingCount: number; supportedCount: number; suspectedCount: number; insufficientEvidence: boolean };
  events: TraceEvent[];
  findings: Finding[];
  dependencyEdges: { source: string; target: string; relationship: string; observed_or_inferred: string }[];
  cascades: { originEventId: string; agentId: string; cascadeRadiusHops: number; blastRadiusEvents: number; agentReach: number; handoffReach: number; propagationRatio: number | null; timeToDetectionMs: number | null; timeToContainmentMs: number | null; outcomeExposure: string; affectedEventIds: string[] }[];
  diagnostics: string[];
  limitations: string[];
};
