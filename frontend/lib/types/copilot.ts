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

export type DatasetCaseSummary = {
  id: string;
  dataset_id: string;
  dataset_name: string;
  source_run_id?: string | null;
  input_payload: Record<string, unknown>;
  expected_behavior: string;
  evaluation_criteria: string[];
  tags: string[];
  metadata: Record<string, unknown>;
};

export type CopilotActionConfirmResult = {
  action_type: string;
  status: "executed" | "failed";
  created: boolean;
  dataset_id: string;
  dataset_case: DatasetCaseSummary;
};
