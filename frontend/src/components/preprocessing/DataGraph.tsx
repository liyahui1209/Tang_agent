import ReactECharts from 'echarts-for-react';
import type { ProcessedTable, TableRelationship } from '../../types';

interface DataGraphProps {
  tables: ProcessedTable[];
  relationships: TableRelationship[];
  onNodeClick?: (tableKey: string) => void;
  onEdgeClick?: (rel: TableRelationship) => void;
}

const COLOR_PALETTE = [
  '#0e7c86',
  '#16a34a',
  '#d97706',
  '#dc2626',
  '#722ed1',
  '#0891b2',
  '#4f46e5',
  '#db2777',
];

function getCategory(table: ProcessedTable): number {
  const key = table.table_key;
  if (key.includes('入组') || key.includes('随访') || key.includes('年度检查')) return 0;
  if (key.includes('签约')) return 1;
  if (key.includes('纳入管理')) return 2;
  if (key.includes('申报') || key.includes('门特')) return 3;
  if (key.includes('家签')) return 4;
  return 5;
}

function getCategoryName(idx: number): string {
  const names = ['管理记录', '签约相关', '纳入管理', '申报/门特', '家签统计', '其他'];
  return names[idx] || '其他';
}

export default function DataGraph({ tables, relationships, onNodeClick, onEdgeClick }: DataGraphProps) {
  const categories = Array.from(new Set(tables.map(getCategory))).sort().map((idx) => ({
    name: getCategoryName(idx),
  }));

  const nodes = tables.map((t) => {
    const size = Math.max(30, Math.min(80, 20 + Math.sqrt(t.row_count) * 0.8));
    return {
      id: t.table_key,
      name: t.table_key,
      symbolSize: size,
      value: t.row_count,
      category: getCategory(t),
      draggable: true,
      label: { show: true, fontSize: 11 },
      businessDesc: t.business_desc,
      fileName: t.file_name,
      columnCount: t.columns.length,
    };
  });

  const links = relationships.map((r) => ({
    source: r.source,
    target: r.target,
    value: r.relationship_type,
    joinFields: r.join_fields,
    confidence: r.confidence,
    businessDesc: r.business_desc,
    lineStyle: {
      width: Math.max(1, r.confidence * 3),
      type: r.relationship_type === '1:1' ? 'solid' : r.relationship_type === '1:N' || r.relationship_type === 'N:1' ? 'dashed' : 'dotted',
    },
    label: {
      show: true,
      formatter: `${r.relationship_type}\n${r.join_fields.join(', ')}`,
      fontSize: 9,
    },
  }));

  const option = {
    tooltip: {
      trigger: 'item',
      formatter: (params: any) => {
        if (params.dataType === 'node') {
          const data = params.data;
          return `<div style="max-width:280px">
            <strong>${data.name}</strong><br/>
            文件：${data.fileName}<br/>
            行数：${data.value?.toLocaleString?.() || data.value}<br/>
            字段数：${data.columnCount}<br/>
            ${data.businessDesc ? `<div style="margin-top:6px;color:var(--text-3)">${data.businessDesc}</div>` : ''}
          </div>`;
        }
        const data = params.data;
        return `<div style="max-width:280px">
          <strong>${data.source} ↔ ${data.target}</strong><br/>
          关系：${data.value}<br/>
          关联字段：${data.joinFields?.join('、')}<br/>
          置信度：${((data.confidence || 0) * 100).toFixed(0)}%<br/>
          ${data.businessDesc ? `<div style="margin-top:6px;color:var(--text-3)">${data.businessDesc}</div>` : ''}
        </div>`;
      },
    },
    legend: {
      data: categories.map((c) => c.name),
      top: 8,
      textStyle: { fontSize: 12 },
    },
    series: [
      {
        type: 'graph',
        layout: 'force',
        data: nodes,
        links: links,
        categories: categories,
        roam: true,
        zoom: 0.85,
        label: { position: 'bottom' },
        force: {
          repulsion: 450,
          edgeLength: [80, 180],
          gravity: 0.1,
        },
        emphasis: {
          focus: 'adjacency',
          lineStyle: { width: 4 },
        },
        edgeSymbol: ['none', 'arrow'],
        edgeSymbolSize: [4, 10],
      },
    ],
    color: COLOR_PALETTE,
  };

  const onEvents = {
    click: (params: any) => {
      if (params.dataType === 'node') {
        onNodeClick?.(params.data.id as string);
      } else if (params.dataType === 'edge') {
        const rel = relationships.find(
          (r) => r.source === params.data.source && r.target === params.data.target
        );
        if (rel) onEdgeClick?.(rel);
      }
    },
  };

  return (
    <ReactECharts
      option={option}
      style={{ width: '100%', height: 600 }}
      onEvents={onEvents}
    />
  );
}
