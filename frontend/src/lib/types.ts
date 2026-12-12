export interface ToolDefinition {
  id: string;
  tool_identifier?: string;
  name: string;
  description: string;
  parameters?: Record<string, any>;
  schema_json?: Record<string, any>;
  category?: string;
  tags?: string[];
  positive_examples?: string[];
  negative_examples?: string[];
}

export interface ToolCollection {
  id: string;
  name: string;
  version: string;
  description?: string;
  tools: ToolDefinition[];
}

export interface TestCase {
  id?: string;
  query_id: string;
  query: string;
  expected_tool_ids?: string[];
  expected_tools?: string[];
  expected_behavior: "TOOL_CALL" | "NO_TOOL";
  category: string;
  difficulty: "easy" | "medium" | "hard";
  split: "train" | "validation" | "test";
  metadata?: Record<string, any>;
}

export interface Candidate {
  id: string;
  candidate_identifier: string;
  iteration: number;
  parent_candidate_id?: string;
  descriptions: Record<string, string>;
  diff_summary: Record<string, { before: string; after: string; is_modified: boolean }>;
  validation_accuracy?: number;
  validation_macro_accuracy?: number;
  validation_no_tool_accuracy?: number;
  validation_avg_latency_ms?: number;
  validation_avg_tokens?: number;
  test_accuracy?: number;
  status: "baseline" | "promoted" | "evaluated" | "rejected";
  rejection_reason?: string;
  created_at: number;
}

export interface ExperimentSummary {
  baseline_val_accuracy: number;
  optimized_val_accuracy: number;
  val_accuracy_lift: number;
  baseline_test_accuracy?: number;
  final_test_accuracy?: number;
  test_accuracy_lift?: number;
  total_candidates: number;
  total_iterations: number;
  confusion_matrix: Record<string, Record<string, number>>;
}

export interface Experiment {
  id: string;
  project_id: string;
  name: string;
  tool_collection_version_id: string;
  dataset_version_id: string;
  target_provider: string;
  target_model: string;
  status: "queued" | "running" | "completed" | "failed";
  stopping_reason?: string;
  best_candidate_id?: string;
  summary_metrics: ExperimentSummary;
  created_at: number;
  completed_at?: number;
}
