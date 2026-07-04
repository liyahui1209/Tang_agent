import { useState, useMemo } from 'react';
import { Card, Tabs, Button, Spin, Alert, Row, Col, Statistic } from 'antd';
import {
  ApartmentOutlined,
  ReloadOutlined,
  DatabaseOutlined,
  FileExcelOutlined,
} from '@ant-design/icons';
import DataGraph from '../components/preprocessing/DataGraph';
import TableDetailDrawer from '../components/preprocessing/TableDetailDrawer';
import ExtractionPanel from '../components/preprocessing/ExtractionPanel';
import {
  usePreprocessingSchema,
  useRefreshPreprocessingSchema,
  useExtractions,
} from '../hooks/useApi';
import type { ProcessedTable, TableRelationship, ExtractionJob } from '../types';

export default function PreprocessingPage() {
  const { data, isLoading, error, refetch } = usePreprocessingSchema();
  const refreshMutation = useRefreshPreprocessingSchema();
  const { data: jobs } = useExtractions();
  const [selectedTable, setSelectedTable] = useState<ProcessedTable | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [activeTab, setActiveTab] = useState('graph');

  const tables: ProcessedTable[] = data?.tables || [];
  const relationships: TableRelationship[] = data?.relationships || [];
  const warnings: string[] = data?.warnings || [];

  const latestJob = useMemo<ExtractionJob | null>(() => {
    if (!jobs || jobs.length === 0) return null;
    return jobs.reduce((latest, job) =>
      new Date(job.created_at) > new Date(latest.created_at) ? job : latest,
    jobs[0]);
  }, [jobs]);

  const statusColor: Record<string, string> = {
    completed: 'var(--success)',
    failed: 'var(--danger)',
    pending: 'var(--warning)',
    running: 'var(--info)',
  };
  const statusLabel: Record<string, string> = {
    completed: '已完成',
    failed: '失败',
    pending: '待处理',
    running: '运行中',
  };

  const handleNodeClick = (tableKey: string) => {
    const table = tables.find((t) => t.table_key === tableKey) || null;
    setSelectedTable(table);
    setDrawerOpen(true);
  };

  const handleRefresh = async () => {
    await refreshMutation.mutateAsync();
  };

  return (
    <div className="page">
      <div className="page-header">
        <div className="ph-icon">
          <DatabaseOutlined />
        </div>
        <div>
          <h1>数据预处理</h1>
          <div className="ph-sub">
            自动梳理 data/processed 中的分散表关系，并抽取生成考核可用的宽表数据
          </div>
        </div>
      </div>

      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small">
            <Statistic
              title="数据表"
              value={tables.length}
              suffix="张"
              prefix={<DatabaseOutlined />}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small">
            <Statistic
              title="表关系"
              value={relationships.length}
              suffix="条"
              prefix={<ApartmentOutlined />}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small">
            <Statistic
              title="抽取任务"
              value={jobs?.length || 0}
              suffix="个"
              prefix={<FileExcelOutlined />}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="stat-card" size="small">
            <Statistic
              title="最近任务"
              value={latestJob ? statusLabel[latestJob.status] : '无记录'}
              valueStyle={{
                color: latestJob ? statusColor[latestJob.status] : 'var(--text-muted)',
              }}
            />
          </Card>
        </Col>
      </Row>

      <Tabs
        activeKey={activeTab}
        onChange={setActiveTab}
        items={[
          {
            key: 'graph',
            label: (
              <span>
                <ApartmentOutlined style={{ marginRight: 4 }} />
                数据关系图谱
              </span>
            ),
            children: (
              <Card
                className="app-card"
                title="表关系 ER 图"
                extra={
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 16,
                    }}
                  >
                    <span
                      style={{
                        fontSize: 13,
                        color: 'var(--text-3)',
                        whiteSpace: 'nowrap',
                      }}
                    >
                      共 {tables.length} 张表，{relationships.length} 条关系
                    </span>
                    <Button
                      size="small"
                      icon={<ReloadOutlined />}
                      loading={refreshMutation.isPending}
                      onClick={handleRefresh}
                    >
                      重新扫描
                    </Button>
                  </div>
                }
              >
                {isLoading ? (
                  <Spin size="large" style={{ display: 'block', margin: '120px auto' }} />
                ) : error ? (
                  <Alert
                    message="加载失败"
                    description={(error as Error).message}
                    type="error"
                    showIcon
                    action={
                      <Button size="small" onClick={() => refetch()}>
                        重试
                      </Button>
                    }
                  />
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                    {warnings.length > 0 && (
                      <Alert
                        message="扫描告警"
                        type="warning"
                        showIcon
                        description={
                          <ul
                            style={{
                              listStyleType: 'disc',
                              paddingLeft: 16,
                              marginTop: 8,
                              fontSize: 13,
                            }}
                          >
                            {warnings.map((item, idx) => (
                              <li key={idx}>{item}</li>
                            ))}
                          </ul>
                        }
                      />
                    )}
                    {tables.length === 0 ? (
                      <Alert
                        message="未在 data/processed 中发现可解析的数据表"
                        type="warning"
                        showIcon
                      />
                    ) : (
                      <div style={{ height: 640 }}>
                        <DataGraph
                          tables={tables}
                          relationships={relationships}
                          onNodeClick={handleNodeClick}
                        />
                      </div>
                    )}
                  </div>
                )}
              </Card>
            ),
          },
          {
            key: 'extract',
            label: (
              <span>
                <FileExcelOutlined style={{ marginRight: 4 }} />
                考核数据抽取
              </span>
            ),
            children: <ExtractionPanel />,
          },
        ]}
      />

      <TableDetailDrawer
        open={drawerOpen}
        table={selectedTable}
        relationships={relationships}
        onClose={() => setDrawerOpen(false)}
      />
    </div>
  );
}
