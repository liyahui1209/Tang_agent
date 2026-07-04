import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Card,
  Radio,
  Input,
  Button,
  Alert,
  Table,
  Tag,
  Space,
  Descriptions,
  Typography,
  Spin,
  Empty,
} from 'antd';
import {
  FileExcelOutlined,
  DatabaseOutlined,
  PlayCircleOutlined,
  DownloadOutlined,
  DashboardOutlined,
} from '@ant-design/icons';
import { useRunExtraction, useExtractions } from '../../hooks/useApi';
import { useSession } from '../../hooks/useSession';
import type { ExtractionJob } from '../../types';

const { Text } = Typography;

export default function ExtractionPanel() {
  const navigate = useNavigate();
  const { setSessionId } = useSession();
  const [outputMode, setOutputMode] = useState<'file' | 'session'>('file');
  const [sessionName, setSessionName] = useState('');
  const [lastResult, setLastResult] = useState<ExtractionJob | null>(null);

  const runMutation = useRunExtraction();
  const { data: jobs, isLoading: jobsLoading } = useExtractions();

  const handleRun = async () => {
    const result = await runMutation.mutateAsync({
      outputMode,
      sessionName: sessionName.trim() || undefined,
    });
    setLastResult(result);
  };

  const handleDownload = (jobId: number) => {
    window.open(`/api/preprocessing/extractions/${jobId}/download`, '_blank');
  };

  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      width: 60,
    },
    {
      title: '输出方式',
      dataIndex: 'output_mode',
      width: 110,
      render: (mode: string) =>
        mode === 'file' ? (
          <Tag icon={<FileExcelOutlined />} color="blue">
            文件导出
          </Tag>
        ) : (
          <Tag icon={<DatabaseOutlined />} color="green">
            写入会话
          </Tag>
        ),
    },
    {
      title: '会话名',
      dataIndex: 'session_name',
      render: (v?: string) => v || '-',
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 100,
      render: (status: string) => {
        const color =
          status === 'completed' ? 'success' : status === 'failed' ? 'error' : 'processing';
        return <Tag color={color}>{status}</Tag>;
      },
    },
    {
      title: '行数',
      dataIndex: 'rows',
      width: 90,
      render: (v?: number | null) => (v == null ? '-' : v.toLocaleString()),
    },
    {
      title: '时间',
      dataIndex: 'created_at',
      width: 180,
      render: (v?: string) => (v ? new Date(v).toLocaleString() : '-'),
    },
    {
      title: '操作',
      key: 'action',
      width: 140,
      render: (_: unknown, record: ExtractionJob) => (
        <Space size="small">
          {record.output_mode === 'file' && record.status === 'completed' && (
            <Button
              size="small"
              icon={<DownloadOutlined />}
              onClick={() => handleDownload(record.id)}
            >
              下载
            </Button>
          )}
          {record.output_mode === 'session' && record.upload_session_id && (
            <Button
              size="small"
              icon={<DashboardOutlined />}
              onClick={() => {
                setSessionId(record.upload_session_id!);
                navigate('/dashboard');
              }}
            >
              查看
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <Card className="app-card" title="考核数据抽取">
        <div style={{ marginBottom: 16, color: 'var(--text-2)', lineHeight: 1.6 }}>
          按照预设规则，以“患者签约明细”为基础粒度，从入组管理、随访管理、年度检查、门特登记等分散表中关联、聚合，生成与 data/raw 对齐的考核宽表。
        </div>

        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          <div>
            <Text strong>输出方式</Text>
            <Radio.Group
              value={outputMode}
              onChange={(e) => setOutputMode(e.target.value)}
              style={{ marginLeft: 16 }}
            >
              <Radio value="file">
                <FileExcelOutlined style={{ marginRight: 4 }} />
                导出 Excel 文件
              </Radio>
              <Radio value="session">
                <DatabaseOutlined style={{ marginRight: 4 }} />
                写入上传会话（可直接进入驾驶舱）
              </Radio>
            </Radio.Group>
          </div>

          <div style={{ maxWidth: 448 }}>
            <Text strong>会话 / 文件名</Text>
            <Input
              placeholder="可选，留空将自动生成时间戳文件名"
              value={sessionName}
              onChange={(e) => setSessionName(e.target.value)}
              style={{ marginTop: 4 }}
            />
          </div>

          <Button
            type="primary"
            icon={<PlayCircleOutlined />}
            loading={runMutation.isPending}
            onClick={handleRun}
            size="large"
          >
            执行抽取
          </Button>

          {runMutation.isPending && (
            <div style={{ padding: '32px 0', textAlign: 'center' }}>
              <Spin tip="正在关联、聚合 processed 数据，请稍候..." />
            </div>
          )}

          {runMutation.error && (
            <Alert
              message="抽取失败"
              description={(runMutation.error as Error).message}
              type="error"
              showIcon
            />
          )}
        </Space>
      </Card>

      {lastResult && lastResult.status === 'completed' && (
        <Card className="app-card" size="small" title="本次抽取结果">
          <Descriptions size="small" column={{ xs: 1, sm: 2, md: 3 }}>
            <Descriptions.Item label="输出方式">
              {lastResult.output_mode === 'file' ? (
                <Tag icon={<FileExcelOutlined />} color="blue">
                  文件导出
                </Tag>
              ) : (
                <Tag icon={<DatabaseOutlined />} color="green">
                  写入会话
                </Tag>
              )}
            </Descriptions.Item>
            <Descriptions.Item label="生成行数">
              <Text strong>{lastResult.rows?.toLocaleString() || '-'}</Text>
            </Descriptions.Item>
            <Descriptions.Item label="完成时间">
              {lastResult.completed_at
                ? new Date(lastResult.completed_at).toLocaleString()
                : '-'}
            </Descriptions.Item>
          </Descriptions>

          <div style={{ marginTop: 16 }}>
            {lastResult.output_mode === 'file' && (
              <Button
                type="primary"
                icon={<DownloadOutlined />}
                onClick={() => handleDownload(lastResult.id)}
              >
                下载 Excel
              </Button>
            )}
            {lastResult.output_mode === 'session' && lastResult.upload_session_id && (
              <Button
                type="primary"
                icon={<DashboardOutlined />}
                onClick={() => {
                  setSessionId(lastResult.upload_session_id!);
                  navigate('/dashboard');
                }}
              >
                前往驾驶舱查看
              </Button>
            )}
          </div>

          {lastResult.message && (
            <Alert
              style={{ marginTop: 16 }}
              type="warning"
              showIcon
              message="抽取提示"
              description={
                <ul
                  style={{
                    listStyleType: 'disc',
                    paddingLeft: 16,
                    marginTop: 8,
                    fontSize: 13,
                  }}
                >
                  {lastResult.message.split('；').map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              }
            />
          )}
        </Card>
      )}

      <Card className="app-card" title="抽取历史">
        {jobsLoading ? (
          <Spin style={{ display: 'block', margin: '40px auto' }} />
        ) : !jobs || jobs.length === 0 ? (
          <Empty description="暂无抽取记录" />
        ) : (
          <Table
            size="small"
            columns={columns}
            dataSource={jobs}
            rowKey="id"
            pagination={{ pageSize: 10 }}
            bordered={false}
          />
        )}
      </Card>
    </div>
  );
}
