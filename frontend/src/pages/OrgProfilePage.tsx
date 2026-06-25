import { useParams, useSearchParams } from 'react-router-dom';
import {
  Descriptions, Card, Row, Col, Tag, Table, Spin, Statistic,
  Alert,
} from 'antd';
import {
  TeamOutlined, WarningOutlined, TrophyOutlined, FileTextOutlined, HomeOutlined,
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import { useOrgProfile, useOrgIndicatorDetail, useQCResults } from '../hooks/useApi';
import type { OrgResult, IndicatorDetail, RecentRecord } from '../types';

const INDICATOR_LABELS: Record<string, string> = {
  satisfaction: '满意度',
  upload_completeness: '上传全面性',
  core_quality: '核心质量',
  hba1c_control: '糖化达标',
  timeliness: '及时率',
  diff_ratio: '差值占比',
  additional_elderly: '附加-老年',
  additional_complex: '附加-复杂',
  additional_visit: '附加-就诊',
};

export default function OrgProfilePage() {
  const { id } = useParams<{ id: string }>();
  const [searchParams] = useSearchParams();
  const sessionId = Number(searchParams.get('session_id') || 1);

  const { data, isLoading } = useOrgProfile(id!, sessionId);
  const { data: indicatorDetails } = useOrgIndicatorDetail(sessionId, id!);
  const { data: qcIssuesAll } = useQCResults(sessionId);
  const qcIssues = Array.isArray(qcIssuesAll) ? qcIssuesAll.filter((q: { org_id?: string }) => q.org_id === id) : [];

  if (isLoading) return <Spin size="large" style={{ display: 'block', margin: '120px auto' }} />;
  if (!data) return <Alert type="error" message="机构数据未找到" showIcon />;

  const assessment: OrgResult = data.assessment;
  const indicators: IndicatorDetail[] = Array.isArray(indicatorDetails)
    ? indicatorDetails
    : [];
  const records: RecentRecord[] = data.recent_records || [];

  // 雷达图
  const radarData = [
    { name: '满意度', value: assessment.satisfaction_score ?? 0, max: 100 },
    { name: '上传全面性', value: assessment.upload_completeness_score ?? 0, max: 25 },
    { name: '核心质量', value: assessment.core_quality_score ?? 0, max: 25 },
    { name: '糖化达标', value: assessment.hba1c_control_score ?? 0, max: 25 },
    { name: '及时率', value: assessment.timeliness_score ?? 0, max: 25 },
  ];

  const radarOption = {
    title: { text: '指标能力图', left: 'center', textStyle: { fontSize: 13, color: '#4b5563' } },
    tooltip: {},
    radar: {
      indicator: radarData.map(d => ({ name: d.name, max: d.max })),
      center: ['50%', '55%'],
      radius: '65%',
      splitArea: { areaStyle: { color: ['#f1f9fa', '#ffffff'] } },
      splitLine: { lineStyle: { color: '#e7ebf0' } },
      axisLine: { lineStyle: { color: '#e7ebf0' } },
    },
    series: [{
      type: 'radar',
      data: [{ value: radarData.map(d => d.value), name: id, areaStyle: { opacity: 0.28 } }],
      itemStyle: { color: '#0e7c86' },
      lineStyle: { color: '#0e7c86' },
    }],
  };

  // 得分构成饼图
  const pieData = [
    { value: Math.max(0, assessment.satisfaction_score), name: '满意度' },
    { value: Math.max(0, assessment.upload_completeness_score), name: '上传全面性' },
    { value: Math.max(0, assessment.core_quality_score), name: '核心质量' },
    { value: Math.max(0, assessment.hba1c_control_score), name: '糖化达标' },
    { value: Math.max(0, assessment.timeliness_score), name: '及时率' },
    { value: Math.max(0, assessment.additional_score), name: '附加分' },
  ].filter(d => d.value > 0);

  const pieOption = {
    title: { text: '得分构成', left: 'center', textStyle: { fontSize: 13, color: '#4b5563' } },
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    color: ['#0e7c86', '#16a34a', '#722ed1', '#d97706', '#0891b2', '#dc2626'],
    series: [{
      type: 'pie',
      radius: ['42%', '70%'],
      data: pieData,
      label: { formatter: '{b}\n{d}%', fontSize: 11, color: '#4b5563' },
    }],
  };

  const riskColor = assessment.risk_level === 'high' ? '#dc2626' : assessment.risk_level === 'medium' ? '#d97706' : '#16a34a';
  const riskLabel = assessment.risk_level === 'high' ? '高风险' : assessment.risk_level === 'medium' ? '中风险' : '低风险';

  const qcColumns = [
    { title: '字段', dataIndex: 'field', key: 'field', width: 100 },
    { title: '类型', dataIndex: 'type', key: 'type', width: 120 },
    { title: '详情', dataIndex: 'detail', key: 'detail' },
    {
      title: '严重度', dataIndex: 'severity', key: 'severity', width: 80,
      render: (s: string) => {
        const colors: Record<string, string> = { error: 'red', warning: 'orange', info: 'blue' };
        return <Tag color={colors[s]}>{s}</Tag>;
      },
    },
  ];

  const recordColumns = [
    { title: '管理类型', dataIndex: 'event_type', key: 'event_type' },
    { title: '业务日期', dataIndex: 'event_date', key: 'event_date' },
    { title: '上传日期', dataIndex: 'upload_date', key: 'upload_date' },
    {
      title: '糖化', dataIndex: 'hba1c', key: 'hba1c',
      render: (v: number | null, r: RecentRecord) => (
        <span style={{ color: r.hba1c_valid === false ? '#dc2626' : undefined }}>
          {v !== null ? v : '-'}
        </span>
      ),
    },
    {
      title: '肌酐', dataIndex: 'creatinine', key: 'creatinine',
      render: (v: number | null, r: RecentRecord) => (
        <span style={{ color: r.creatinine_valid === false ? '#dc2626' : undefined }}>
          {v !== null ? v : '-'}
        </span>
      ),
    },
    {
      title: 'LDL-C', dataIndex: 'ldl_c', key: 'ldl_c',
      render: (v: number | null, r: RecentRecord) => (
        <span style={{ color: r.ldl_c_valid === false ? '#dc2626' : undefined }}>
          {v !== null ? v : '-'}
        </span>
      ),
    },
  ];

  return (
    <div className="page">
      <div className="page-header" style={{ marginBottom: 16 }}>
        <div className="ph-icon"><HomeOutlined /></div>
        <div>
          <h1>{id} · 机构画像</h1>
          <div className="ph-sub">机构多维度指标诊断 · 雷达图 / 得分构成 / 质控与样本记录</div>
        </div>
      </div>

      {/* 得分概览卡片 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col xs={12} sm={6}>
          <Card className="stat-card">
            <Statistic
              title="最终得分" value={assessment.final_score}
              precision={2} prefix={<TrophyOutlined />} suffix="分"
              valueStyle={{ color: assessment.final_score < 50 ? '#dc2626' : assessment.final_score < 70 ? '#d97706' : '#16a34a', fontSize: 28 }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card">
            <Statistic title="全市排名" value={`第 ${assessment.rank || '-'} 名`} prefix={<TeamOutlined />} />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card">
            <Statistic title="风险等级" value={riskLabel} valueStyle={{ color: riskColor }} />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card">
            <Statistic title="数据记录" value={data.total_records} suffix="条" />
          </Card>
        </Col>
      </Row>

      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small"><Statistic title="签约患者" value={data.total_patients} /></Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small">
            <Statistic title="质控异常" value={data.qc_total} valueStyle={{ color: data.qc_total > 0 ? '#dc2626' : '#16a34a' }} />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small">
            <Statistic title="错误" value={data.qc_error} valueStyle={{ color: data.qc_error > 0 ? '#dc2626' : '#16a34a' }} />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small">
            <Statistic title="警告" value={data.qc_warning} valueStyle={{ color: data.qc_warning > 0 ? '#d97706' : '#16a34a' }} />
          </Card>
        </Col>
      </Row>

      {/* 图表 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col xs={24} lg={12}>
          <Card className="app-card"><ReactECharts option={radarOption} style={{ height: 350 }} /></Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card className="app-card"><ReactECharts option={pieOption} style={{ height: 350 }} /></Card>
        </Col>
      </Row>

      {/* 详细指标 */}
      <Card className="app-card" title="分项指标得分" style={{ marginBottom: 16 }}>
        <Descriptions bordered size="small" column={{ xs: 1, sm: 2, md: 4 }}>
          <Descriptions.Item label="满意度 (30%)">{assessment.satisfaction_score?.toFixed(2)} / 100</Descriptions.Item>
          <Descriptions.Item label="上传全面性">{assessment.upload_completeness_score?.toFixed(2)} / 25</Descriptions.Item>
          <Descriptions.Item label="核心质量">{assessment.core_quality_score?.toFixed(2)} / 25</Descriptions.Item>
          <Descriptions.Item label="糖化达标率">{assessment.hba1c_control_score?.toFixed(2)} / 25</Descriptions.Item>
          <Descriptions.Item label="上传及时率">{assessment.timeliness_score?.toFixed(2)} / 25</Descriptions.Item>
          <Descriptions.Item label="附加评价">{assessment.additional_score?.toFixed(2)} / 20</Descriptions.Item>
          <Descriptions.Item label="差值占比">
            <Tag color={(assessment.diff_ratio || 0) > 0.5 ? 'red' : (assessment.diff_ratio || 0) > 0.2 ? 'orange' : 'green'}>
              {((assessment.diff_ratio || 0) * 100).toFixed(1)}%
            </Tag>
          </Descriptions.Item>
          <Descriptions.Item label="兑现建议">{assessment.settlement_suggestion}</Descriptions.Item>
        </Descriptions>
      </Card>

      {/* 指标细节 */}
      {indicators && indicators.length > 0 && (
        <Card className="app-card" title="原始指标值" style={{ marginBottom: 16 }} size="small">
          <Table
            dataSource={indicators.map((ind, i) => ({ ...ind, key: i }))}
            columns={[
              { title: '指标编码', dataIndex: 'code', render: (c: string) => INDICATOR_LABELS[c] || c },
              { title: '原始值', dataIndex: 'value', render: (v: number) => v?.toFixed(4) },
              { title: '得分', dataIndex: 'score', render: (v: number) => v?.toFixed(2) },
            ]}
            size="small"
            pagination={false}
          />
        </Card>
      )}

      {/* 质控清单 */}
      {Array.isArray(qcIssues) && qcIssues.length > 0 && (
        <Card className="app-card"
          title={<><WarningOutlined /> 质控异常清单 ({qcIssues.length} 条)</>}
          style={{ marginBottom: 16 }}
        >
          <Table dataSource={qcIssues} columns={qcColumns} rowKey="id" size="small" pagination={{ pageSize: 10 }} />
        </Card>
      )}

      {/* 样本记录 */}
      <Card className="app-card" title={<><FileTextOutlined /> 数据样本 (最近 20 条)</>} size="small">
        <Table dataSource={records.map((r, i) => ({ ...r, key: i }))} columns={recordColumns} size="small" scroll={{ x: 600 }} pagination={false} />
      </Card>
    </div>
  );
}
