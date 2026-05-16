export type EvidenceRef = {
  evidence_type: string;
  title: string;
  summary: string;
  source_id?: string | null;
};

export type SuggestedAction = {
  action_type: string;
  action_id?: string | null;
  status: "pending" | "confirmed" | "executed" | "failed" | "cancelled";
  title: string;
  description: string;
};

export type RunDiagnosis = {
  session_id: string;
  assistant_message_id: string;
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
  action_id: string;
  session_id: string;
  status: "executed" | "failed";
  created: boolean;
  dataset_id: string;
  dataset_case: DatasetCaseSummary;
};

export type CopilotMessageSummary = {
  id: string;
  role: "user" | "assistant" | string;
  content: string;
  scope: Record<string, unknown>;
  evidence_refs: unknown[];
  action_refs: string[];
  created_at: string;
};

export type CopilotActionSummary = {
  id: string;
  action_type: string;
  status: string;
  summary: string;
  payload: Record<string, unknown>;
  result_payload?: Record<string, unknown> | null;
};

export type CopilotSessionMessages = {
  session_id: string;
  messages: CopilotMessageSummary[];
  actions: CopilotActionSummary[];
};

export type CopilotSessionSummary = {
  id: string;
  title: string;
  scope: Record<string, unknown>;
  message_count: number;
  pending_action_count: number;
  last_message_role?: string | null;
  last_message_preview?: string | null;
  created_at: string;
  updated_at: string;
};

export type CopilotSessionList = {
  total: number;
  items: CopilotSessionSummary[];
};
