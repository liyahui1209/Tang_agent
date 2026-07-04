import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import * as api from '../api';

export function useDashboard(sessionId: number) {
  return useQuery({
    queryKey: ['dashboard', sessionId],
    queryFn: () => api.fetchDashboard(sessionId),
  });
}

export function useSessions() {
  return useQuery({
    queryKey: ['sessions'],
    queryFn: () => api.fetchSessions(),
  });
}

export function useQCResults(sessionId: number) {
  return useQuery({
    queryKey: ['qc', sessionId],
    queryFn: () => api.fetchQCResults(sessionId),
  });
}

export function useQCSummary(sessionId: number) {
  return useQuery({
    queryKey: ['qcSummary', sessionId],
    queryFn: () => api.fetchQCSummary(sessionId),
  });
}

export function useIndicators(sessionId: number) {
  return useQuery({
    queryKey: ['indicators', sessionId],
    queryFn: () => api.fetchIndicators(sessionId),
  });
}

export function useIndicatorsPage(sessionId: number, page: number) {
  return useQuery({
    queryKey: ['indicatorsPage', sessionId, page],
    queryFn: () => api.fetchIndicatorsPage(sessionId, page),
  });
}

export function useOrgIndicatorDetail(sessionId: number, orgId: string) {
  return useQuery({
    queryKey: ['orgIndicator', sessionId, orgId],
    queryFn: () => api.fetchOrgIndicatorDetail(sessionId, orgId),
    enabled: !!orgId,
  });
}

export function useOrgProfile(orgId: string, sessionId: number) {
  return useQuery({
    queryKey: ['org', orgId, sessionId],
    queryFn: () => api.fetchOrgProfile(orgId, sessionId),
    enabled: !!orgId,
  });
}

export function useRunQC() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (sessionId: number) => api.runQC(sessionId),
    onSuccess: (_data, sessionId) => {
      client.invalidateQueries({ queryKey: ['qc', sessionId] });
      client.invalidateQueries({ queryKey: ['qcSummary', sessionId] });
    },
  });
}

export function useCalculateIndicators() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (sessionId: number) => api.calculateIndicators(sessionId),
    onSuccess: (_data, sessionId) => {
      client.invalidateQueries({ queryKey: ['indicators', sessionId] });
      client.invalidateQueries({ queryKey: ['dashboard', sessionId] });
      client.invalidateQueries({ queryKey: ['indicatorsPage', sessionId] });
    },
  });
}

export function useGenerateReport() {
  return useMutation({
    mutationFn: (params: { sessionId: number; reportType: 'gov' | 'org'; orgId?: string }) =>
      api.generateReport(params.sessionId, params.reportType, params.orgId),
  });
}

export function useLoadSample() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api.loadSampleData(),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['sessions'] });
    },
  });
}

// ===== 数据预处理 =====

export function usePreprocessingSchema() {
  return useQuery({
    queryKey: ['preprocessing', 'schema'],
    queryFn: () => api.fetchPreprocessingSchema(),
  });
}

export function useRefreshPreprocessingSchema() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api.refreshPreprocessingSchema(),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['preprocessing', 'schema'] });
    },
  });
}

export function usePreprocessingTableDetail(tableKey: string) {
  return useQuery({
    queryKey: ['preprocessing', 'table', tableKey],
    queryFn: () => api.fetchPreprocessingTableDetail(tableKey),
    enabled: !!tableKey,
  });
}

export function useRunExtraction() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (params: { outputMode: 'file' | 'session'; sessionName?: string }) =>
      api.runExtraction(params.outputMode, params.sessionName),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['preprocessing', 'extractions'] });
      client.invalidateQueries({ queryKey: ['sessions'] });
    },
  });
}

export function useExtractions() {
  return useQuery({
    queryKey: ['preprocessing', 'extractions'],
    queryFn: () => api.fetchExtractions(),
  });
}
