import { useState } from 'react';
import { Table, Tag, Button, Space, Input, Card, Statistic, Row, Col, Spin } from 'antd';
import { SearchOutlined, BarChartOutlined } from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import { useNavigate } from 'react-router-dom';
import { useIndicators, useCalculateIndicators } from '../hooks/useApi';
import { useSession } from '../hooks/useSession';
import type { OrgResult } from '../types';

export default function IndicatorPage() {
  const { sessionId } = useSession();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const { data: allData, isLoading, refetch } = useIndicators(sessionId);
  const calculateMutation = useCalculateIndicators();
  const navigate = useNavigate();

  const results: OrgResult[] = Array.isArray(allData) ? allData : [];
  const filtered = search
    ? results.filter(r => r.org_id.toLowerCase().includes(search.toLowerCase()))
    : results;

  const pageSize = 20;
  const total = filtered.length;
  const paged = filtered.slice((page - 1) * pageSize, page * pageSize);

  const handleCalculate = async () => {
    await calculateMutation.mutateAsync(sessionId);
    refetch();
  };

  // 得分分布概览图
  const scoreOption = {
    title: { text: '各机构指标得分分布', left: 'center', textStyle: { fontSize: 13, color: '#4b5563' } },
    tooltip: { trigger: 'axis' },
    legend: { data: ['上传全面性', '核心质量', '糖化达标', '及时率'], bottom: 0, textStyle: { color: '#6b7280' } },
    grid: { left: 50, right: 20, bottom: 50, top: 40 },
    color: ['#0e7c86', '#16a34a', '#722ed1', '#d97706'],
    xAxis: { type: 'category', data: results.map(r => r.org_id), axisLabel: { show: false } },
    yAxis: { type: 'value', max: 25 },
    series: [
      { name: '上传全面性', type: 'bar', stack: 'x', data: results.map(r => r.upload_completeness_score) },
      { name: '核心质量', type: 'bar', stack: 'x', data: results.map(r => r.core_quality_score) },
      { name: '糖化达标', type: 'bar', stack: 'x', data: results.map(r => r.hba1c_control_score) },
      { name: '及时率', type: 'bar', stack: 'x', data: results.map(r => r.timeliness_score) },
    ],
  };

  const columns = [
    {
      title: '排名', dataIndex: 'rank', key: 'rank', width: 60,
      sorter: (a: OrgResult, b: OrgResult) => (a.rank || 0) - (b.rank || 0),
    },
    {
      title: '机构ID', dataIndex: 'org_id', key: 'org_id', fixed: 'left' as const, width: 100,
      render: (id: string) => (
        <a onClick={() => navigate(`/orgs/${id}?session_id=${sessionId}`)} style={{ fontWeight: 600 }}>
          {id}
        </a>
      ),
    },
    {
      title: '满意度', dataIndex: 'satisfaction_score', key: 'satisfaction', width: 90,
      render: (v: number) => v?.toFixed(1),
    },
    {
      title: '上传全面性', dataIndex: 'upload_completeness_score', key: 'completeness', width: 100,
      render: (v: number) => (
        <span style={{ color: v < 10 ? '#dc2626' : v < 18 ? '#d97706' : '#16a34a' }}>
          {v?.toFixed(1)}
        </span>
      ),
    },
    {
      title: '核心质量', dataIndex: 'core_quality_score', key: 'quality', width: 90,
      render: (v: number) => (
        <span style={{ color: v < 10 ? '#dc2626' : v < 18 ? '#d97706' : '#16a34a' }}>
          {v?.toFixed(1)}
        </span>
      ),
    },
    {
      title: '糖化达标', dataIndex: 'hba1c_control_score', key: 'hba1c', width: 90,
      render: (v: number) => (
        <span style={{ color: v < 10 ? '#dc2626' : v < 18 ? '#d97706' : '#16a34a' }}>
          {v?.toFixed(1)}
        </span>
      ),
    },
    {
      title: '及时率', dataIndex: 'timeliness_score', key: 'timeliness', width: 80,
      render: (v: number) => v?.toFixed(1),
    },
    {
      title: '附加分', dataIndex: 'additional_score', key: 'additional', width: 80,
      render: (v: number) => (
        <span style={{ color: v > 10 ? '#16a34a' : '#bfbfbf' }}>{v?.toFixed(1)}</span>
      ),
    },
    {
      title: '最终得分', dataIndex: 'final_score', key: 'final_score', width: 100,
      sorter: (a: OrgResult, b: OrgResult) => a.final_score - b.final_score,
      defaultSortOrder: 'descend' as const,
      render: (v: number) => (
        <strong style={{
          color: v < 50 ? '#dc2626' : v < 70 ? '#d97706' : '#16a34a',
          fontSize: 15,
        }}>
          {v?.toFixed(2)}
        </strong>
      ),
    },
    {
      title: '风险', dataIndex: 'risk_level', key: 'risk', width: 70,
      render: (r: string) => {
        const colors: Record<string, string> = { low: 'green', medium: 'orange', high: 'red' };
        const labels: Record<string, string> = { low: '低', medium: '中', high: '高' };
        return <Tag color={colors[r]}>{labels[r]}</Tag>;
      },
    },
  ];

  if (isLoading) return <Spin size="large" style={{ display: 'block', margin: '120px auto' }} />;

  const avgScore = results.length > 0
    ? results.reduce((s, r) => s + r.final_score, 0) / results.length
    : 0;

  return (
    <div className="page">
      <div className="page-header" style={{ justifyContent: 'space-between', alignItems: 'flex-end' }}>
        <div style={{ display: 'flex', gap: 14 }}>
          <div className="ph-icon"><BarChartOutlined /></div>
          <div>
            <h1>指标测算</h1>
            <div className="ph-sub">机构分项指标得分与排名 · 点击机构ID查看画像详情</div>
          </div>
        </div>
        <Space>
          <Button type="primary" onClick={handleCalculate} loading={calculateMutation.isPending} icon={<BarChartOutlined />}>
            重新计算
          </Button>
          <Input
            prefix={<SearchOutlined />}
            placeholder="搜索机构ID..."
            value={search}
            onChange={e => { setSearch(e.target.value); setPage(1); }}
            style={{ width: 200 }}
            allowClear
          />
        </Space>
      </div>

      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small"><Statistic title="机构总数" value={results.length} /></Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small"><Statistic title="平均得分" value={avgScore} precision={2} suffix="分" valueStyle={{ color: '#0e7c86' }} /></Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small">
            <Statistic title="高风险" value={results.filter(r => r.risk_level === 'high').length} valueStyle={{ color: '#dc2626' }} suffix="家" />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small">
            <Statistic title="安全机构" value={results.filter(r => r.risk_level === 'low').length} valueStyle={{ color: '#16a34a' }} suffix="家" />
          </Card>
        </Col>
      </Row>

      <Card className="app-card" style={{ marginBottom: 16 }}>
        <ReactECharts option={scoreOption} style={{ height: 350 }} />
      </Card>

      <Table
        dataSource={paged}
        columns={columns}
        rowKey="org_id"
        scroll={{ x: 1000 }}
        size="middle"
        pagination={{
          current: page,
          pageSize,
          total,
          onChange: p => setPage(p),
          showSizeChanger: false,
          showTotal: (t, range) => `${range[0]}-${range[1]} / 共 ${t} 家机构`,
        }}
      />
    </div>
  );
}
