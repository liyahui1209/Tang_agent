import { useState, useCallback } from 'react';
import { Button, Card, Segmented, Input, Space, Spin, Alert, message } from 'antd';
import {
  FileTextOutlined, AuditOutlined, CopyOutlined, PrinterOutlined,
} from '@ant-design/icons';
import MarkdownView from '../components/common/MarkdownView';
import { useSession } from '../hooks/useSession';
import { generateReport } from '../api';
import type { ReportResult } from '../types';

export default function ReportPage() {
  const { sessionId } = useSession();
  const [reportType, setReportType] = useState<'gov' | 'org'>('gov');
  const [orgId, setOrgId] = useState('');
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<ReportResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await generateReport(sessionId, reportType, reportType === 'org' ? orgId : undefined);
      setReport(data);
    } catch (e) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string };
      setError(err?.response?.data?.detail || err?.message || '报告生成失败');
      setReport(null);
    }
    setLoading(false);
  }, [sessionId, reportType, orgId]);

  const handleCopy = () => {
    if (report?.markdown) {
      navigator.clipboard.writeText(report.markdown)
        .then(() => message.success('已复制 Markdown'))
        .catch(() => message.error('复制失败'));
    }
  };

  const handlePrint = () => {
    const html = report?.markdown || '';
    const w = window.open('', '_blank');
    if (w) {
      w.document.write(`<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><title>糖策Agent报告</title>
      <style>
      body{font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;max-width:900px;margin:32px auto;padding:0 24px;color:#1f2937;line-height:1.8;}
      h1{text-align:center;font-size:24px;border-bottom:2px solid #0e7c86;padding-bottom:10px;margin-bottom:6px;}
      h2{font-size:18px;color:#096068;border-left:4px solid #0e7c86;padding-left:10px;margin-top:24px;}
      blockquote{background:#f1f9fa;border-left:3px solid #0e7c86;padding:8px 14px;border-radius:6px;color:#4b5563;}
      table{border-collapse:collapse;width:100%;font-size:13.5px;margin:12px 0;}
      th{background:#f1f9fa;color:#096068;font-weight:600;text-align:left;padding:9px 12px;border:1px solid #e7ebf0;}
      td{padding:8px 12px;border:1px solid #eef2f6;}
      tr:nth-child(even) td{background:#fafbfc;}
      code{background:#f3f4f6;padding:1px 5px;border-radius:4px;font-size:12.5px;color:#be185d;}
      </style></head><body></body></html>`);
      const md = html;
      // 极简 Markdown→HTML 渲染(够打印用)
      // 注入到 body;使用 MarkdownView 不便,这里直接用简单转换
      w.document.body.innerHTML = simpleMd(md);
      w.document.close();
      w.focus();
      w.onload = () => { w.print(); };
    }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div className="ph-icon"><FileTextOutlined /></div>
        <div>
          <h1>考核报告</h1>
          <div className="ph-sub">生成医保部门版 / 机构整改版考核评价报告,支持复制与打印导出</div>
        </div>
      </div>

      <Card className="app-card no-print" style={{ marginBottom: 16, borderRadius: 14 }}>
        <Space wrap size="middle">
          <Space>
            <span style={{ fontSize: 13, color: 'var(--text-2)' }}>类型</span>
            <Segmented
              value={reportType}
              onChange={(v) => setReportType(v as 'gov' | 'org')}
              options={[
                { value: 'gov', label: <span><AuditOutlined /> 医保部门版</span> },
                { value: 'org', label: <span><FileTextOutlined /> 机构整改版</span> },
              ]}
            />
          </Space>
          {reportType === 'org' && (
            <Space>
              <span style={{ fontSize: 13, color: 'var(--text-2)' }}>机构ID</span>
              <Input
                value={orgId}
                onChange={e => setOrgId(e.target.value)}
                placeholder="如 HOSP_0001"
                style={{ width: 160 }}
              />
            </Space>
          )}
          <Button
            type="primary"
            icon={<FileTextOutlined />}
            onClick={handleGenerate}
            loading={loading}
            disabled={reportType === 'org' && !orgId.trim()}
          >
            生成报告
          </Button>
          {report && (
            <>
              <Button icon={<CopyOutlined />} onClick={handleCopy}>复制 Markdown</Button>
              <Button icon={<PrinterOutlined />} onClick={handlePrint}>打印 / 导出 PDF</Button>
            </>
          )}
        </Space>
      </Card>

      {error && (
        <Alert
          type="error" message={error} closable showIcon
          style={{ marginBottom: 16, borderRadius: 10 }}
          onClose={() => setError(null)}
          className="no-print"
        />
      )}

      {loading && (
        <div style={{ textAlign: 'center', padding: 80 }}>
          <Spin size="large" />
          <div style={{ marginTop: 16, color: 'var(--text-3)' }}>正在生成报告…</div>
        </div>
      )}

      {report && !loading && (
        <Card
          className="app-card"
          style={{ borderRadius: 14 }}
          styles={{ body: { padding: '32px 40px', background: '#fff' } }}
        >
          <div style={{ maxHeight: 'calc(100vh - 300px)', overflow: 'auto', paddingRight: 6 }}>
            <MarkdownView className="report-doc">{report.markdown}</MarkdownView>
          </div>
        </Card>
      )}
    </div>
  );
}

/* 极简 Markdown→HTML 渲染(仅供打印弹窗使用) */
function simpleMd(md: string): string {
  const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const lines = esc(md).split('\n');
  let html = '';
  let inTable = false;
  let inList = false;
  const closeTable = () => { if (inTable) { html += '</tbody></table>'; inTable = false; } };
  const closeList = () => { if (inList) { html += '</ul>'; inList = false; } };
  for (const raw of lines) {
    const line = raw.replace(/\r$/, '');
    if (!line.trim()) { closeTable(); closeList(); continue; }
    // 标题
    const hMatch = line.match(/^(#{1,6})\s+(.*)$/);
    if (hMatch) { closeTable(); closeList(); const lvl = hMatch[1].length; html += `<h${lvl}>${inlineMd(hMatch[2])}</h${lvl}>`; continue; }
    // 引用
    if (line.startsWith('> ')) { closeTable(); closeList(); html += `<blockquote>${inlineMd(line.slice(2))}</blockquote>`; continue; }
    // 表格
    if (line.trim().startsWith('|') && line.trim().endsWith('|')) {
      closeList();
      const cells = line.trim().slice(1, -1).split('|').map(c => c.trim());
      if (cells.every(c => /^:?-{2,}:?$/.test(c))) { continue; }
      if (!inTable) { html += '<table><thead><tr>'; cells.forEach(c => html += `<th>${inlineMd(c)}</th>`); html += '</tr></thead><tbody>'; inTable = true; continue; }
      html += '<tr>'; cells.forEach(c => html += `<td>${inlineMd(c)}</td>`); html += '</tr>';
      continue;
    }
    closeTable();
    // 列表
    if (line.startsWith('- ') || line.startsWith('  - ')) {
      if (!inList) { html += '<ul>'; inList = true; }
      html += `<li>${inlineMd(line.replace(/^\s*-\s/, ''))}</li>`;
      continue;
    }
    closeList();
    html += `<p>${inlineMd(line)}</p>`;
  }
  closeTable(); closeList();
  return html;
}

function inlineMd(s: string): string {
  return s
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code>$1</code>');
}