export type SourceType = "url" | "file" | "text";
export type DocumentStatus = "uploaded" | "extracted" | "failed";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type ExplanationLevel = "simple" | "standard" | "detailed";
export type LLMMode = "ai" | "rule-based";

export interface Document {
  id: number;
  filename: string;
  source_type: SourceType;
  source_url: string | null;
  content_hash: string | null;
  file_size: number | null;
  mime_type: string | null;
  status: DocumentStatus;
  uploaded_at: string;
  extracted_text: string | null;
}

export interface Clause {
  id: number;
  analysis_id: number;
  category: string;
  original_text: string;
  simplified_text: string | null;
  risk_level: RiskLevel;
  risk_rationale: string | null;
  confidence: number | null;
  source_location: string | null;
  paragraph_index: number | null;
  evidence: Record<string, unknown> | null;
  suggested_questions: string[] | null;
  created_at: string;
}

export interface Analysis {
  id: number;
  document_id: number;
  status: string;
  summary: string | null;
  risk_distribution: Record<string, number> | null;
  explanation_level: ExplanationLevel;
  llm_mode: LLMMode;
  created_at: string;
  clauses: Clause[];
}

export interface HistoryItem {
  id: number;
  document_id: number;
  filename: string;
  source_type: SourceType;
  status: DocumentStatus;
  created_at: string;
}

export interface Citation {
  clause_id: number;
  category: string;
  source_location: string | null;
  quote: string;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  document_does_not_specify: boolean;
}

export interface ClauseDiff {
  clause_id: number;
  analysis_id?: number | null;
  category: string;
  change_type: "added" | "removed" | "modified";
  text_a: string | null;
  text_b: string | null;
  similarity?: number;
  risk_level_a?: RiskLevel | null;
  risk_level_b?: RiskLevel | null;
  risk_delta?: number;
  impact: string | null;
}

export interface ComparisonResponse {
  analysis_id_a: number;
  analysis_id_b: number;
  added: ClauseDiff[];
  removed: ClauseDiff[];
  modified: ClauseDiff[];
  impact_summary: string | null;
  counts?: { added: number; removed: number; modified: number; total: number };
  risk_changes?: { escalated: number; reduced: number; unchanged: number };
}

export interface IngestResponse {
  document_id: number | null;
  status: string;
  extracted_length: number;
  source_type: string;
  discovered_documents: Array<{ title: string; url: string; matched_keyword: string }> | null;
  message: string;
}

export interface DocumentListItem {
  id: number;
  filename: string;
  source_type: string;
  source_url: string | null;
  file_size: number | null;
  mime_type: string | null;
  status: string;
  failure_reason: string | null;
  page_count: number | null;
  uploaded_at: string | null;
  retention_delete_at: string | null;
  has_analysis: boolean;
}

export interface User {
  id: number;
  email: string;
  username: string | null;
  is_active: boolean;
  role: string;
  oauth_provider: string | null;
}

export interface OAuthProvider {
  name: string;
  configured: boolean;
}

export interface BriefDeadline {
  label: string;
  value: string;
  days: number;
  context: string;
  clause_id: number | null;
  category: string | null;
  confidence: number;
}

export interface BriefConcern {
  clause_id: number;
  category: string;
  label: string;
  risk_level: RiskLevel;
  quote: string;
  plain_english: string | null;
  why_it_matters: string;
  recommended_action: string;
  source_location: string | null;
  confidence: number | null;
}

export interface BriefAction {
  id: string;
  priority: "now" | "soon" | "good_to_know";
  title: string;
  detail: string;
  clause_ids: number[];
  deadline: BriefDeadline | null;
}

export interface BriefRight {
  right: string;
  basis: string;
  clause_category: string | null;
}

export interface BriefContact {
  company: string | null;
  website: string | null;
  emails: string[];
  address: string | null;
}

export interface CompoundRiskClause {
  clause_id: number;
  category: string;
  label: string;
  risk_level: RiskLevel;
  quote: string;
}

export interface CompoundRisk {
  id: string;
  title: string;
  severity: RiskLevel;
  summary: string;
  why_it_matters: string;
  recommended_action: string;
  categories: string[];
  clauses: CompoundRiskClause[];
}

export type LensPriority = "privacy" | "money" | "disputes" | "ownership" | "exit";

export interface LensPriorityResult {
  id: LensPriority;
  label: string;
  description: string;
  score: number;
  grade: string;
  verdict: string;
  status: "clear" | "watch" | "concern";
  status_label: string;
  clause_count: number;
  categories_found: string[];
  top_clause: {
    clause_id: number | null;
    category: string;
    label: string;
    risk_level: RiskLevel;
    quote: string;
  } | null;
}

export interface PriorityLens {
  analysis_id: number;
  selected: LensPriority[];
  priorities: LensPriorityResult[];
  overall: {
    score: number;
    grade: string;
    verdict: string;
  };
  weakest: LensPriority;
  strongest: LensPriority;
  headline: string;
  summary: string;
  disclaimer: string;
}

export interface TermsReceipt {
  receipt_version: number;
  issued_at: string;
  analysis_id: number;
  document: {
    id?: number | null;
    filename?: string | null;
    source_type?: string | null;
    source_url?: string | null;
    uploaded_at?: string | null;
  };
  document_sha256: string;
  clause_count: number;
  grade: string;
  score: number;
  risk_distribution: Record<string, number>;
  top_categories: string[];
  signature: string;
  signature_algorithm: string;
}

export interface ReceiptVerification {
  valid: boolean;
  reason: string;
  issued_at?: string;
  analysis_id?: number;
  grade?: string;
  score?: number;
  clause_count?: number;
  document_sha256?: string;
}

export type RightsFramework = "gdpr" | "ccpa" | "lgpd" | "pipeda";

export type ReportFormat = "pdf" | "txt" | "json";

export interface ReportPreferences {
  default_format: ReportFormat;
  rights_framework: RightsFramework | null;
  lens_priorities: LensPriority[];
  updated_at: string | null;
}

export interface DecisionBrief {
  analysis_id: number;
  document: {
    id: number | null;
    filename: string;
    source_type: string;
    source_url: string | null;
    uploaded_at: string | null;
  };
  generated_at: string;
  score: number;
  grade: string;
  verdict: string;
  headline: string;
  risk_distribution: Record<RiskLevel, number>;
  document_date: { label: string; value: string } | null;
  top_concerns: BriefConcern[];
  actions: BriefAction[];
  deadlines: BriefDeadline[];
  money_terms: Array<{
    value: string;
    context: string;
    clause_id: number | null;
    category: string | null;
  }>;
  rights: {
    frameworks: string[];
    items: BriefRight[];
    notes: string;
  };
  contact: BriefContact;
  compound_risks: CompoundRisk[];
  questions_to_ask: string[];
  positives: string[];
  stats: {
    total_clauses: number;
    high_or_critical: number;
    categories_detected: number;
    categories_available: number;
  };
  disclaimer: string;
}

export interface ShareLink {
  id: number;
  analysis_id: number;
  token: string;
  created_at: string | null;
  expires_at: string | null;
  revoked_at: string | null;
  view_count: number;
  last_viewed_at: string | null;
  url: string;
}

export interface SharedReport {
  share: ShareLink;
  analysis: Analysis;
  brief: DecisionBrief;
}

export interface Watch {
  id: number;
  url: string;
  label: string | null;
  check_interval_days: number;
  is_active: boolean;
  last_document_id: number | null;
  last_analysis_id: number | null;
  last_checked_at: string | null;
  last_change_at: string | null;
  last_status: "pending" | "first_check" | "changed" | "unchanged" | "error";
  last_error: string | null;
  unread_events: number;
  created_at: string | null;
}

export interface WatchNotificationPreference {
  enabled: boolean;
  email: string;
}

export interface WatchEvent {
  id: number;
  watch_id: number;
  document_id: number | null;
  analysis_id: number | null;
  previous_analysis_id: number | null;
  change_type: "first_check" | "changed" | "unchanged" | "error";
  summary: string | null;
  diff: ComparisonResponse | null;
  seen: boolean;
  created_at: string | null;
}
