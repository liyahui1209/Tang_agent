// ===== 后端响应类型 =====

export interface SessionSummary {
  id: number;
  name: string;
  source: string;
  status: string;
  records: number;
  orgs: number;
  patients: number;
  created_at: string;
}

export interface UploadResult {
  session_id: number;
  total_records: number;
  total_orgs: number;
  total_patients: number;
}

export interface QCIssue {
  id: number;
  org_id: string;
  patient_id: string;
  record_id: string;
  field: string;
  type: string;
  detail: string;
  severity: 'error' | 'warning' | 'info';
}

export interface QCSummary {
  session_id: number;
  total: number;
  by_type: Record<string, number>;
  by_severity: Record<string, number>;
  top_orgs: [string, number][];
}

export interface IndicatorDetail {
  code: string;
  value: number;
  score: number;
}

export interface OrgResult {
  org_id: string;
  rank: number;
  satisfaction_score: number;
  upload_completeness_score: number;
  core_quality_score: number;
  hba1c_control_score: number;
  timeliness_score: number;
  additional_score: number;
  diff_ratio: number;
  base_score: number;
  final_score: number;
  risk_level: 'low' | 'medium' | 'high';
  settlement_suggestion: string;
}

export interface PagedIndicators {
  total: number;
  page: number;
  page_size: number;
  items: OrgResult[];
}

export interface OrgProfile {
  org_id: string;
  total_records: number;
  total_patients: number;
  qc_total: number;
  qc_error: number;
  qc_warning: number;
  assessment: OrgResult & { indicators?: IndicatorDetail[] };
  recent_records: RecentRecord[];
}

export interface RecentRecord {
  event_type: string;
  event_date: string | null;
  upload_date: string | null;
  hba1c: number | null;
  hba1c_valid: boolean | null;
  creatinine: number | null;
  creatinine_valid: boolean | null;
  ldl_c: number | null;
  ldl_c_valid: boolean | null;
  age: number | null;
}

export interface DashboardData {
  session_id: number;
  org_count: number;
  avg_score: number;
  max_score: number;
  min_score: number;
  median_score: number;
  risk_high: number;
  risk_medium: number;
  risk_low: number;
  total_deduction: number;
}

export interface ReportResult {
  report_type: 'gov' | 'org';
  session_id: number;
  org_id?: string;
  summary?: DashboardData;
  markdown: string;
}

export interface AgentResponse {
  answer: string;
  supporting_data: Record<string, unknown>;
  related_orgs: string[];
}

// ===== 数据预处理 =====

export interface ProcessedColumn {
  name: string;
  canonical_name: string;
  dtype: 'string' | 'number' | 'date';
  sample_values: (string | number | boolean | null)[];
  business_desc?: string;
}

export interface ProcessedTable {
  table_key: string;
  file_name: string;
  sheet_name: string;
  row_count: number;
  columns: ProcessedColumn[];
  sample_records: Record<string, string | number | boolean | null>[];
  business_desc?: string;
  updated_at?: string;
}

export interface TableRelationship {
  source: string;
  target: string;
  join_fields: string[];
  relationship_type: '1:1' | '1:N' | 'N:M' | 'N:1';
  confidence: number;
  business_desc?: string;
}

export interface SchemaData {
  tables: ProcessedTable[];
  relationships: TableRelationship[];
  warnings: string[];
  generated_at: string;
}

export interface ExtractionJob {
  id: number;
  output_mode: 'file' | 'session';
  session_name?: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  rows?: number;
  upload_session_id?: number;
  file_path?: string;
  message?: string;
  created_at: string;
  completed_at?: string;
}
