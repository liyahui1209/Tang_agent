import { Card, Row, Col, Statistic, Table, Tag, Spin } from 'antd';
import {
  TeamOutlined, TrophyOutlined, AlertOutlined,
  SafetyCertificateOutlined, RiseOutlined, FallOutlined,
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import { useNavigate } from 'react-router-dom';
import { useDashboard, useIndicators } from '../hooks/useApi';
import { useSession } from '../hooks/useSession';
import type { OrgResult } from '../types';

const CHART_PALETTE = ['#0e7c86', '#16a34a', '#d97706', '#dc2626', '#722ed1', '#0891b2'];

export default function DashboardPage() {
  const { sessionId } = useSession();
  const { data, isLoading } = useDashboard(sessionId);
  const { data: indicators } = useIndicators(sessionId);
  const navigate = useNavigate();

  if (isLoading || !data) return <Spin size="large" style={{ display: 'block', margin: '120px auto' }} />;

  const orgResults: OrgResult[] = indicators || [];

  // 得分分布柱状图
  const distBins = [0, 40, 50, 60, 70, 80, 90, 101];
  const distCounts = distBins.slice(0, -1).map((lo, i) => {
    const hi = distBins[i + 1];
    return orgResults.filter(r => r.final_score >= lo && r.final_score < hi).length;
  });

  const distOption = {
    title: { text: '机构得分分布', left: 'center', textStyle: { fontSize: 13, color: '#4b5563' } },
    tooltip: { trigger: 'axis' },
    grid: { top: 40, left: 50, right: 24, bottom: 40 },
    color: CHART_PALETTE,
    xAxis: {
      type: 'category',
      data: ['<40', '40-50', '50-60', '60-70', '70-80', '80-90', '90-100'],
      axisLabel: { fontSize: 11 },
    },
    yAxis: { type: 'value', name: '机构数' },
    series: [{
      type: 'bar',
      data: distCounts,
      itemStyle: {
        borderRadius: [4, 4, 0, 0],
        color: (p: { dataIndex: number }) => {
          const colors = ['#dc2626', '#dc2626', '#d97706', '#d97706', '#0e7c86', '#16a34a', '#16a34a'];
          return colors[p.dataIndex] || '#0e7c86';
        },
      },
      markLine: {
        silent: true,
        lineStyle: { color: '#9ca3af', type: 'dashed' },
        data: [{ type: 'average', name: '平均' }],
      },
    }],
  };

  // 风险分布饼图
  const riskOption = {
    title: { text: '风险等级分布', left: 'center', textStyle: { fontSize: 13, color: '#4b5563' } },
    tooltip: { trigger: 'item', formatter: '{b}: {c} 家 ({d}%)' },
    series: [{
      type: 'pie',
      radius: ['42%', '70%'],
      label: { formatter: '{b}\n{c}家' },
      data: [
        { value: data.risk_low, name: '低风险', itemStyle: { color: '#16a34a' } },
        { value: data.risk_medium, name: '中风险', itemStyle: { color: '#d97706' } },
        { value: data.risk_high, name: '高风险', itemStyle: { color: '#dc2626' } },
      ],
    }],
  };

  // Top10 与 Bottom10 柱状图
  const sorted = [...orgResults].sort((a, b) => b.final_score - a.final_score);
  const top10 = sorted.slice(0, 10);
  const bottom10 = sorted.slice(-10).reverse();

  const rankOption = {
    title: { text: '机构得分排名', left: 'center', textStyle: { fontSize: 13, color: '#4b5563' } },
    tooltip: { trigger: 'axis' },
    legend: { data: ['前10', '末10'], top: 18, right: 20 },
    grid: { top: 55, left: 50, right: 24, bottom: 60 },
    xAxis: { type: 'category', data: top10.map(r => r.org_id), axisLabel: { rotate: 45, fontSize: 10 } },
    yAxis: { type: 'value', min: 0, max: 100, name: '得分' },
    series: [
      { name: '前10', type: 'bar', data: top10.map(r => r.final_score), itemStyle: { color: '#16a34a', borderRadius: [4, 4, 0, 0] } },
      { name: '末10', type: 'bar', data: bottom10.map(r => r.final_score), itemStyle: { color: '#dc2626', borderRadius: [4, 4, 0, 0] } },
    ],
  };

  const riskColumns = [
    {
      title: '机构', dataIndex: 'org_id', key: 'org_id',
      render: (id: string) => <a onClick={() => navigate(`/orgs/${id}?session_id=${sessionId}`)}>{id}</a>,
    },
    {
      title: '得分', dataIndex: 'final_score', key: 'final_score',
      sorter: (a: OrgResult, b: OrgResult) => a.final_score - b.final_score,
      render: (v: number) => <strong>{v.toFixed(2)}</strong>,
    },
    { title: '排名', dataIndex: 'rank', key: 'rank' },
    {
      title: '风险', dataIndex: 'risk_level', key: 'risk',
      render: (r: string) => {
        const colors: Record<string, string> = { low: 'green', medium: 'orange', high: 'red' };
        const labels: Record<string, string> = { low: '低', medium: '中', high: '高' };
        return <Tag color={colors[r]}>{labels[r]}</Tag>;
      },
    },
  ];

  const highRiskOrgs = orgResults.filter(r => r.risk_level === 'high');

  return (
    <div className="page">
      <div className="page-header">
        <div className="ph-icon"><TrophyOutlined /></div>
        <div>
          <h1>考核驾驶舱</h1>
          <div className="ph-sub">Session #{sessionId} · 2025 医保协议年度糖尿病门特按人头总额付费考核</div>
        </div>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={12} sm={8} md={4}>
          <Card className="stat-card"><Statistic title="参评机构" value={data.org_count} prefix={<TeamOutlined />} suffix="家" /></Card>
        </Col>
        <Col xs={12} sm={8} md={4}>
          <Card className="stat-card"><Statistic title="平均得分" value={data.avg_score} precision={2} prefix={<TrophyOutlined />} suffix="分" valueStyle={{ color: '#0e7c86' }} /></Card>
        </Col>
        <Col xs={12} sm={8} md={4}>
          <Card className="stat-card">
            <Statistic title="中位得分" value={data.median_score} precision={2} prefix={<RiseOutlined />} suffix="分" valueStyle={{ color: '#0e7c86' }} />
          </Card>
        </Col>
        <Col xs={12} sm={8} md={4}>
          <Card className="stat-card">
            <Statistic
              title="高风险机构" value={data.risk_high} prefix={<AlertOutlined />}
              valueStyle={{ color: data.risk_high > 0 ? '#dc2626' : '#16a34a' }}
              suffix="家"
            />
          </Card>
        </Col>
        <Col xs={12} sm={8} md={4}>
          <Card className="stat-card"><Statistic title="得分区间" value={`${data.min_score?.toFixed(0)}~${data.max_score?.toFixed(0)}`} prefix={<FallOutlined />} /></Card>
        </Col>
        <Col xs={12} sm={8} md={4}>
          <Card className="stat-card">
            <Statistic title="安全机构" value={data.risk_low} prefix={<SafetyCertificateOutlined />} valueStyle={{ color: '#16a34a' }} suffix="家" />
          </Card>
        </Col>
      </Row>

      <Row gutter={16} style={{ marginTop: 20 }}>
        <Col xs={24} lg={12}>
          <Card className="app-card"><ReactECharts option={distOption} style={{ height: 340 }} /></Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card className="app-card"><ReactECharts option={riskOption} style={{ height: 340 }} /></Card>
        </Col>
      </Row>

      <Card className="app-card" title="机构得分排名概览" style={{ marginTop: 20 }}>
        <ReactECharts option={rankOption} style={{ height: 350 }} />
      </Card>

      {highRiskOrgs.length > 0 && (
        <Card className="app-card" title={<span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}><AlertOutlined style={{ color: '#dc2626' }} /> 风险机构清单</span>} style={{ marginTop: 20 }}>
          <Table dataSource={highRiskOrgs} columns={riskColumns} rowKey="org_id" size="small" pagination={false} />
        </Card>
      )}
    </div>
  );
}
