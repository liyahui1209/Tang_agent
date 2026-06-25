import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface Props {
  children: string;
  className?: string;
}

/**
 * 统一的 Markdown 渲染组件:
 * - 支持 GFM(表格、任务列表、删除线等)
 * - 表格统一包一层 .table-wrap(横向滚动 + 圆角边框)
 * - 不渲染原始 HTML,避免样式不一致与 XSS 风险
 */
export default function MarkdownView({ children, className }: Props) {
  return (
    <div className={`md-body ${className || ''}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          table: (props) => (
            <div className="table-wrap">
              <table {...props} />
            </div>
          ),
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}