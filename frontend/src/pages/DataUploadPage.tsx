import { useState } from 'react';
import {
  Typography, Upload, Button, Card, Table, Tag, Steps, message, Space,
  Alert, Descriptions, Row, Col, Statistic,
} from 'antd';
import { InboxOutlined, CheckCircleOutlined, ExclamationCircleOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { uploadFile, loadSampleData, runQC, calculateIndicators } from '../api';
import { useQCResults, useQCSummary, useSessions } from '../hooks/useApi';
import { useSession } from '../hooks/useSession';
import type { UploadResult, QCIssue, QCSummary } from '../types';

const { Text } = Typography;
const { Dragger } = Upload;

export default function DataUploadPage() {
  const { sessionId, setSessionId } = useSession();
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<UploadResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [qcRunning, setQcRunning] = useState(false);
  const [calcRunning, setCalcRunning] = useState(false);
  const [activeStep, setActiveStep] = useState(0);

  const { data: sessions, refetch: refetchSessions } = useSessions();
  const { data: qcIssues, refetch: refetchQC } = useQCResults(sessionId);
  const { data: qcSummary, refetch: refetchQCSummary } = useQCSummary(sessionId);

  const handleUpload = async (file: File) => {
    setUploading(true);
    setError(null);
    try {
      const res = await uploadFile(file);
      setResult(res);
      setSessionId(res.session_id);
      setActiveStep(1);
      message.success(`成功导入 ${res.total_records} 条记录，${res.total_orgs} 家机构`);
      refetchSessions();
    } catch (e) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string };
      setError(err?.response?.data?.detail || err?.message || '上传失败');
      message.error('上传失败');
    }
    setUploading(false);
    return false; // prevent default upload
  };

  const handleLoadSample = async () => {
    setUploading(true);
    setError(null);
    try {
      const res = await loadSampleData();
      setResult(res);
      setSessionId(res.session_id);
      setActiveStep(1);
      message.success(`已加载样本数据: ${res.total_records} 条记录，${res.total_orgs} 家机构`);
      refetchSessions();
    } catch (e) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string };
      setError(err?.response?.data?.detail || err?.message || '加载失败');
    }
    setUploading(false);
  };

  const handleRunQC = async () => {
    setQcRunning(true);
    try {
      const res = await runQC(sessionId);
      message.success(`质控完成: ${res.issues} 条异常`);
      setActiveStep(2);
      refetchQC();
      refetchQCSummary();
    } catch (e) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string };
      message.error('质控失败: ' + (err?.response?.data?.detail || err?.message));
    }
    setQcRunning(false);
  };

  const handleCalculate = async () => {
    setCalcRunning(true);
    try {
      const res = await calculateIndicators(sessionId);
      message.success(`测算完成: ${res.org_count} 家机构评分已生成`);
      setActiveStep(3);
    } catch (e) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string };
      message.error('测算失败: ' + (err?.response?.data?.detail || err?.message));
    }
    setCalcRunning(false);
  };

  const qcSummaryData: QCSummary | null = qcSummary;
  const qcIssuesData: QCIssue[] = Array.isArray(qcIssues) ? qcIssues : [];

  const severityColor: Record<string, string> = { error: 'red', warning: 'orange', info: 'blue' };
  const severityLabel: Record<string, string> = { error: '错误', warning: '警告', info: '提示' };

  const qcColumns = [
    { title: '机构', dataIndex: 'org_id', key: 'org_id', width: 80 },
    { title: '字段', dataIndex: 'field', key: 'field', width: 100 },
    { title: '类型', dataIndex: 'type', key: 'type', width: 120 },
    { title: '详情', dataIndex: 'detail', key: 'detail' },
    {
      title: '严重度', dataIndex: 'severity', key: 'severity', width: 80,
      render: (s: string) => <Tag color={severityColor[s]}>{severityLabel[s]}</Tag>,
    },
  ];

  return (
    <div className="page">
      <div className="page-header">
        <div className="ph-icon"><InboxOutlined /></div>
        <div>
          <h1>数据导入</h1>
          <div className="ph-sub">上传 Excel/CSV 或一键加载样本数据,经质控与评分后用于考核分析</div>
        </div>
      </div>

      {/* Session 选择器 */}
      {sessions && sessions.length > 0 && (
        <Card className="app-card" size="small" style={{ marginBottom: 16 }}>
          <Space>
            <Text strong>当前 Session:</Text>
            <select
              value={sessionId}
              onChange={e => { setSessionId(Number(e.target.value)); setActiveStep(0); }}
              style={{ padding: '4px 8px', borderRadius: 4, border: '1px solid #d9d9d9' }}
            >
              {sessions.map((s: { id: number; name: string; records: number; orgs: number; status: string }) => (
                <option key={s.id} value={s.id}>
                  #{s.id} {s.name} ({s.records}条 / {s.orgs}家) — {s.status}
                </option>
              ))}
            </select>
          </Space>
        </Card>
      )}

      <Steps
        current={activeStep}
        style={{ marginBottom: 24 }}
        items={[
          { title: '上传数据', icon: <InboxOutlined /> },
          { title: '数据质控', icon: <ExclamationCircleOutlined /> },
          { title: '指标测算', icon: <ThunderboltOutlined /> },
          { title: '完成', icon: <CheckCircleOutlined /> },
        ]}
      />

      {error && <Alert type="error" message={error} closable style={{ marginBottom: 16 }} onClose={() => setError(null)} />}

      {/* Step 1: 上传 */}
      <Card className="app-card" title="步骤 1: 上传数据文件" style={{ marginBottom: 16 }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Dragger
            accept=".xlsx,.xls,.csv"
            showUploadList={false}
            beforeUpload={handleUpload}
            disabled={uploading}
          >
            <p className="ant-upload-drag-icon"><InboxOutlined /></p>
            <p className="ant-upload-text">点击或拖拽 Excel/CSV 文件到此处</p>
            <p className="ant-upload-hint">支持 .xlsx / .xls / .csv 格式</p>
          </Dragger>
          <div style={{ textAlign: 'center' }}>
            <Button type="dashed" onClick={handleLoadSample} loading={uploading} icon={<ThunderboltOutlined />}>
              一键加载样本数据 (11000 条)
            </Button>
          </div>
        </Space>
      </Card>

      {result && (
        <Card className="app-card" title="导入结果" style={{ marginBottom: 16 }}>
          <Descriptions column={4} size="small">
            <Descriptions.Item label="Session ID">{result.session_id}</Descriptions.Item>
            <Descriptions.Item label="总记录数">{result.total_records}</Descriptions.Item>
            <Descriptions.Item label="机构数">{result.total_orgs}</Descriptions.Item>
            <Descriptions.Item label="患者数">{result.total_patients}</Descriptions.Item>
          </Descriptions>
        </Card>
      )}

      {/* Step 2: 质控 */}
      <Card
        className="app-card"
        title="步骤 2: 数据质控"
        style={{ marginBottom: 16 }}
        extra={
          <Button type="primary" onClick={handleRunQC} loading={qcRunning} disabled={!result}>
            运行质控
          </Button>
        }
      >
        {qcSummaryData ? (
          <div>
            <Row gutter={16} style={{ marginBottom: 16 }}>
              <Col span={6}>
                <Statistic title="异常总数" value={qcSummaryData.total} />
              </Col>
              <Col span={6}>
                <Statistic title="错误" value={qcSummaryData.by_severity?.error || 0} valueStyle={{ color: '#dc2626' }} />
              </Col>
              <Col span={6}>
                <Statistic title="警告" value={qcSummaryData.by_severity?.warning || 0} valueStyle={{ color: '#d97706' }} />
              </Col>
              <Col span={6}>
                <Statistic title="提示" value={qcSummaryData.by_severity?.info || 0} valueStyle={{ color: '#0e7c86' }} />
              </Col>
            </Row>

            {Object.keys(qcSummaryData.by_type).length > 0 && (
              <Card className="app-card" title="异常类型分布" size="small" style={{ marginBottom: 16 }}>
                {Object.entries(qcSummaryData.by_type).map(([type, count]) => (
                  <Tag key={type} style={{ margin: 4 }}>{type}: {count}</Tag>
                ))}
              </Card>
            )}

            <Table
              dataSource={qcIssuesData.slice(0, 100)}
              columns={qcColumns}
              rowKey="id"
              size="small"
              scroll={{ x: 600 }}
              pagination={{ pageSize: 20, showSizeChanger: false }}
            />
          </div>
        ) : (
          <Text type="secondary">{result ? '点击"运行质控"按钮执行数据质量检查' : '请先上传数据'}</Text>
        )}
      </Card>

      {/* Step 3: 测算 */}
      <Card
        className="app-card"
        title="步骤 3: 指标测算与评分"
        extra={
          <Button type="primary" onClick={handleCalculate} loading={calcRunning} disabled={!qcSummaryData}>
            执行评分测算
          </Button>
        }
      >
        {activeStep >= 3 ? (
          <Alert type="success" message="评分计算完成！可前往「指标测算」页面查看详细排名" showIcon />
        ) : (
          <Text type="secondary">{qcSummaryData ? '点击"执行评分测算"计算机构得分' : '请先运行质控'}</Text>
        )}
      </Card>
    </div>
  );
}
