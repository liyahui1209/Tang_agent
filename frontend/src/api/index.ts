import axios from 'axios';

const api = axios.create({ baseURL: '/api' });

// ===== 数据上传 =====
export const uploadFile = (file: File) => {
  const form = new FormData();
  form.append('file', file);
  return api.post('/upload', form).then(r => r.data);
};

export const loadSampleData = () =>
  api.post('/upload/sample').then(r => r.data);

export const fetchSessions = () =>
  api.get('/upload/sessions').then(r => r.data);

export const fetchSessionDetail = (sessionId: number) =>
  api.get(`/upload/sessions/${sessionId}`).then(r => r.data);

export const fetchSessionPreview = (sessionId: number, limit = 20) =>
  api.get(`/upload/sessions/${sessionId}/preview`, { params: { limit } }).then(r => r.data);

// ===== 数据质控 =====
export const runQC = (sessionId: number) =>
  api.post(`/qc/${sessionId}`).then(r => r.data);

export const fetchQCResults = (sessionId: number, severity?: string, orgId?: string) =>
  api.get(`/qc/${sessionId}`, { params: { severity, org_id: orgId } }).then(r => r.data);

export const fetchQCSummary = (sessionId: number) =>
  api.get(`/qc/${sessionId}/summary`).then(r => r.data);

// ===== 指标计算 =====
export const calculateIndicators = (sessionId: number) =>
  api.post(`/indicators/calculate/${sessionId}`).then(r => r.data);

export const fetchIndicators = (sessionId: number, sortBy = 'final_score', asc = false) =>
  api.get(`/indicators/${sessionId}`, { params: { sort_by: sortBy, asc } }).then(r => r.data);

export const fetchIndicatorsPage = (sessionId: number, page: number, pageSize = 20) =>
  api.get(`/indicators/${sessionId}/page/${page}`, { params: { page_size: pageSize } }).then(r => r.data);

export const fetchOrgIndicatorDetail = (sessionId: number, orgId: string) =>
  api.get(`/indicators/${sessionId}/org/${orgId}`).then(r => r.data);

// ===== 驾驶舱 =====
export const fetchDashboard = (sessionId: number) =>
  api.get(`/dashboard/${sessionId}`).then(r => r.data);

// ===== 机构画像 =====
export const fetchOrgProfile = (orgId: string, sessionId: number) =>
  api.get(`/orgs/${orgId}`, { params: { session_id: sessionId } }).then(r => r.data);

// ===== 报告生成 =====
export const generateReport = (sessionId: number, reportType: 'gov' | 'org', orgId?: string) =>
  api.post('/reports/generate', null, {
    params: { session_id: sessionId, report_type: reportType, org_id: orgId },
  }).then(r => r.data);

// ===== Agent 问答（SSE 流式）=====

/** Agent 流式事件类型 */
export type AgentEvent =
  | { event: 'tool'; data: { kind: string; data: unknown; summary_hint?: string } }
  | { event: 'token'; data: string }
  | { event: 'done'; data: { mode: 'llm' | 'template' | 'template_fallback'; error?: string } }
  | { event: 'error'; data: string };

/**
 * 流式调用 /api/agent/ask，逐 token / 事件回调
 * @param onEvent 每次接收到一个事件时回调
 */
export async function askAgentStream(
  sessionId: number,
  question: string,
  onEvent: (ev: AgentEvent) => void,
  orgId?: string,
  signal?: AbortSignal,
): Promise<void> {
  const resp = await fetch('/api/agent/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, question, org_id: orgId }),
    signal,
  });
  if (!resp.ok || !resp.body) {
    throw new Error(`Agent 请求失败: ${resp.status}`);
  }
  const reader = resp.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    // 按 \n\n 切分 SSE 事件
    const parts = buffer.split('\n\n');
    buffer = parts.pop() || '';
    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith('data:')) continue;
      const payload = line.slice(5).trim();
      if (payload === '[DONE]') return;
      try {
        const ev = JSON.parse(payload) as AgentEvent;
        onEvent(ev);
      } catch {
        // ignore malformed line
      }
    }
  }
}

/** 检查 LLM 是否配置(用于显示降级提示) */
export const fetchAgentStatus = () =>
  api.get('/agent/status').then(r => r.data) as Promise<{ llm_configured: boolean; providers: { deepseek: boolean; qwen: boolean } }>;

// ===== 数据预处理 =====

export const fetchPreprocessingSchema = () =>
  api.get('/preprocessing/schema').then(r => r.data as import('../types').SchemaData);

export const refreshPreprocessingSchema = () =>
  api.post('/preprocessing/schema/refresh').then(r => r.data as import('../types').SchemaData);

export const fetchPreprocessingTableDetail = (tableKey: string) =>
  api.get(`/preprocessing/tables/${encodeURIComponent(tableKey)}`).then(r => r.data as import('../types').ProcessedTable);

export const runExtraction = (outputMode: 'file' | 'session', sessionName?: string) =>
  api.post('/preprocessing/extract', { output_mode: outputMode, session_name: sessionName }).then(r => r.data as import('../types').ExtractionJob);

export const fetchExtractions = () =>
  api.get('/preprocessing/extractions').then(r => r.data as import('../types').ExtractionJob[]);

export const fetchExtraction = (jobId: number) =>
  api.get(`/preprocessing/extractions/${jobId}`).then(r => r.data as import('../types').ExtractionJob);

export const downloadExtraction = (jobId: number) =>
  api.get(`/preprocessing/extractions/${jobId}/download`, { responseType: 'blob' });
