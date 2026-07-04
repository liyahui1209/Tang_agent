import { Drawer, Table, Descriptions, Tag, Typography, Card } from 'antd';
import type { ProcessedTable, TableRelationship } from '../../types';

interface TableDetailDrawerProps {
  open: boolean;
  table?: ProcessedTable | null;
  relationships?: TableRelationship[];
  onClose: () => void;
}

const { Text } = Typography;

export default function TableDetailDrawer({
  open,
  table,
  relationships = [],
  onClose,
}: TableDetailDrawerProps) {
  if (!table) return null;

  const related = relationships.filter(
    (r) => r.source === table.table_key || r.target === table.table_key
  );

  const columns = [
    {
      title: '字段名',
      dataIndex: 'name',
      key: 'name',
      width: 180,
    },
    {
      title: 'Canonical',
      dataIndex: 'canonical_name',
      key: 'canonical_name',
      width: 160,
      render: (v: string) => <Text type="secondary">{v}</Text>,
    },
    {
      title: '类型',
      dataIndex: 'dtype',
      key: 'dtype',
      width: 90,
      render: (v: string) => <Tag>{v}</Tag>,
    },
    {
      title: '样例值',
      dataIndex: 'sample_values',
      key: 'sample_values',
      render: (vals: any[]) => (
        <span style={{ color: 'var(--text-3)' }}>
          {vals?.slice(0, 3).map((v, i) => (
            <span key={i} style={{ marginRight: 8 }}>
              {String(v)}
            </span>
          ))}
        </span>
      ),
    },
    {
      title: '业务说明',
      dataIndex: 'business_desc',
      key: 'business_desc',
      render: (v?: string) => v || <Text type="secondary">-</Text>,
    },
  ];

  return (
    <Drawer
      title={table.table_key}
      width={720}
      open={open}
      onClose={onClose}
      styles={{ body: { paddingBottom: 24 } }}
    >
      <Descriptions
        size="small"
        column={2}
        bordered={false}
        style={{ marginBottom: 24 }}
      >
        <Descriptions.Item label="来源文件">{table.file_name}</Descriptions.Item>
        <Descriptions.Item label="Sheet">{table.sheet_name}</Descriptions.Item>
        <Descriptions.Item label="行数">{table.row_count.toLocaleString()}</Descriptions.Item>
        <Descriptions.Item label="字段数">{table.columns.length}</Descriptions.Item>
      </Descriptions>

      {table.business_desc && (
        <Card className="app-card" size="small" style={{ marginBottom: 16 }}>
          <Text strong>业务说明</Text>
          <div style={{ marginTop: 4, color: 'var(--text-2)', lineHeight: 1.6 }}>
            {table.business_desc}
          </div>
        </Card>
      )}

      <Card className="app-card" size="small" title="字段列表" style={{ marginBottom: 16 }}>
        <Table
          size="small"
          columns={columns}
          dataSource={table.columns}
          rowKey="name"
          pagination={false}
          bordered={false}
          scroll={{ y: 320 }}
        />
      </Card>

      {related.length > 0 && (
        <div>
          <div
            style={{
              marginBottom: 8,
              fontSize: 14,
              fontWeight: 600,
              color: 'var(--text)',
            }}
          >
            关联关系
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {related.map((r, idx) => {
              const other = r.source === table.table_key ? r.target : r.source;
              return (
                <div
                  key={idx}
                  style={{
                    padding: 12,
                    background: 'var(--surface-2)',
                    borderRadius: 'var(--r-md)',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Tag color="blue">{r.relationship_type}</Tag>
                    <Text strong>{other}</Text>
                    <Text type="secondary">({r.join_fields.join('、')})</Text>
                  </div>
                  {r.business_desc && (
                    <div
                      style={{
                        marginTop: 4,
                        color: 'var(--text-2)',
                        fontSize: 13,
                        lineHeight: 1.5,
                      }}
                    >
                      {r.business_desc}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </Drawer>
  );
}
