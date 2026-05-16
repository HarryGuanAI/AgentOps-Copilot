export type EvidenceRef = {
  evidence_type: string;
  title: string;
  summary: string;
  source_id?: string | null;
};

export type SuggestedAction = {
  action_type: string;
  status: "pending" | "confirmed" | "executed" | "failed" | "cancelled";
  title: string;
  description: string;
};

export type RunDiagnosis = {
  run_id: string;
  trace_id: string;
  diagnosis_conclusion: string;
  evidence_refs: EvidenceRef[];
  business_risks: string[];
  optimization_suggestions: string[];
  suggested_actions: SuggestedAction[];
};
