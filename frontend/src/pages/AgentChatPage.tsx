import { useState, useRef, useEffect } from 'react';
import { Input, Button, Alert } from 'antd';
import {
  SendOutlined, RobotOutlined, UserOutlined, BulbOutlined, StopOutlined,
} from '@ant-design/icons';
import MarkdownView from '../components/common/MarkdownView';
import { useSession } from '../hooks/useSession';
import { askAgentStream, fetchAgentStatus, type AgentEvent } from '../api';

const { TextArea } = Input;

interface Message {
  role: 'user' | 'agent';
  content: string;
  meta?: string;
}

const QUICK_QUESTIONS = [
  'HOSP_0083 这家机构怎么样',
  '高风险机构有哪些',
  '得分最低的 5 家',
  '差值占比是什么',
  '总体情况',
  '为什么 HOSP_0194 得分低',
];

const STORAGE_KEY = 'tangce_agent_chat_history';

const DEFAULT_MESSAGES: Message[] = [{
  role: 'agent',
  content:
    '你好,我是「糖策 Agent」。\n\n我可以帮你:\n- 查询机构得分和排名\n- 分析机构扣分原因\n- 识别风险机构\n- 生成考核报告\n\n试试左侧的快捷提问,或直接在下方输入问题。',
}];

function loadMessages(): Message[] {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      const parsed = JSON.parse(stored) as Message[];
      if (Array.isArray(parsed) && parsed.length > 0) {
        return parsed;
      }
    }
  } catch {
    // ignore parse errors
  }
  return DEFAULT_MESSAGES;
}

function saveMessages(messages: Message[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
  } catch {
    // ignore storage errors
  }
}

export default function AgentChatPage() {
  const { sessionId } = useSession();
  const [messages, setMessages] = useState<Message[]>(loadMessages);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [llmStatus, setLlmStatus] = useState<{ deepseek: boolean; qwen: boolean } | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages]);

  useEffect(() => {
    saveMessages(messages);
  }, [messages]);

  useEffect(() => {
    fetchAgentStatus()
      .then(s => setLlmStatus(s.providers))
      .catch(() => setLlmStatus({ deepseek: false, qwen: false }));
  }, []);

  const streamingIdx = useRef<number>(-1);

  const handleSend = async (raw?: string) => {
    const trimmed = (raw ?? input).trim();
    if (!trimmed || loading) return;
    setInput('');

    const userMsg: Message = { role: 'user', content: trimmed };
    setMessages(prev => {
      const next = [...prev, userMsg];
      streamingIdx.current = next.length;
      return [...next, { role: 'agent', content: '' }];
    });

    setLoading(true);
    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await askAgentStream(
        sessionId,
        trimmed,
        (ev: AgentEvent) => {
          if (ev.event === 'token') {
            setMessages(prev => {
              const next = [...prev];
              const last = next[next.length - 1];
              if (last && last.role === 'agent') {
                next[next.length - 1] = { ...last, content: last.content + ev.data };
              }
              return next;
            });
          } else if (ev.event === 'done') {
            setMessages(prev => {
              const next = [...prev];
              const last = next[next.length - 1];
              if (last && last.role === 'agent') {
                const meta = ev.data.mode === 'llm'
                  ? 'LLM 增强回答'
                  : ev.data.mode === 'template_fallback'
                    ? 'LLM 不可用 · 已降级模板'
                    : '模板回答';
                next[next.length - 1] = { ...last, meta };
              }
              return next;
            });
          } else if (ev.event === 'error') {
            setMessages(prev => {
              const next = [...prev];
              const last = next[next.length - 1];
              if (last && last.role === 'agent') {
                next[next.length - 1] = { ...last, content: `请求出错:${ev.data}`, meta: '出错' };
              }
              return next;
            });
          }
        },
        undefined,
        controller.signal,
      );
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      setMessages(prev => {
        const next = [...prev];
        const last = next[next.length - 1];
        if (last && last.role === 'agent') {
          next[next.length - 1] = {
            ...last,
            content: `请求失败:${msg}`,
            meta: '出错',
          };
        }
        return next;
      });
    } finally {
      setLoading(false);
      abortRef.current = null;
      streamingIdx.current = -1;
    }
  };

  const handleStop = () => {
    abortRef.current?.abort();
  };

  const llmOn = !llmStatus ? null : llmStatus.deepseek || llmStatus.qwen;
  const llmHint = !llmStatus
    ? null
    : llmOn
      ? `LLM 已就绪:${llmStatus.deepseek ? 'DeepSeek' : ''}${llmStatus.deepseek && llmStatus.qwen ? ' · ' : ''}${llmStatus.qwen ? 'Qwen' : ''}`
      : '未配置 LLM,回答走模板。配置 DEEPSEEK_API_KEY 或 QWEN_API_KEY 可启用智能解读。';

  return (
    <div className="chat-page">
      <style>{`
        .chat-page { display: flex; flex-direction: column; height: calc(100vh - 56px - 56px); }
        .chat-toolbar { margin-bottom: 14px; }
        .quick-pills {
          display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
        }
        .pill {
          cursor: pointer; border: 1px solid var(--border);
          background: var(--surface); color: var(--text-2);
          padding: 5px 13px; border-radius: 999px; font-size: 12.5px;
          display: inline-flex; align-items: center; gap: 5px;
          transition: all 0.18s; line-height: 1.5;
        }
        .pill:hover {
          border-color: var(--brand); color: var(--brand-strong);
          background: var(--brand-tint); transform: translateY(-1px);
          box-shadow: var(--shadow-sm);
        }
        .pill .anticon { color: var(--brand); font-size: 12px; }

        .msg-list {
          flex: 1; overflow-y: auto; padding: 4px 2px 8px;
          display: flex; flex-direction: column; gap: 18px;
          background: var(--surface);
          border: 1px solid var(--border);
          border-radius: var(--r-lg);
          padding: 20px 22px;
          box-shadow: var(--shadow-xs);
        }
        .row { display: flex; gap: 11px; max-width: 100%; }
        .row.user { flex-direction: row-reverse; }
        .avatar {
          width: 36px; height: 36px; border-radius: 50%;
          color: #fff; display: flex; align-items: center; justify-content: center;
          flex-shrink: 0; font-size: 16px; box-shadow: var(--shadow-sm);
        }
        .avatar.agent { background: linear-gradient(135deg, #0e7c86, #0aa9b5); }
        .avatar.user { background: linear-gradient(135deg, #4b5563, #6b7280); }

        .bubble {
          max-width: min(720px, calc(100% - 56px));
          border-radius: var(--r-lg); padding: 12px 16px;
          position: relative; font-size: 14px; word-break: break-word;
          box-shadow: var(--shadow-xs);
        }
        .bubble.agent { background: var(--surface); border: 1px solid var(--border); border-top-left-radius: 5px; }
        .bubble.user {
          background: linear-gradient(135deg, #0e7c86, #0aa9b5);
          color: #fff; border-top-right-radius: 5px;
          box-shadow: 0 2px 10px rgba(14,124,134,0.22);
        }
        .bubble.user .md-body, .bubble.user .md-body p, .bubble.user .md-body strong { color: #fff; }
        .bubble.user .md-body code {
          background: rgba(255,255,255,0.18); border-color: rgba(255,255,255,0.25); color: #fff;
        }

        .caster {
          display: inline-flex; align-items: center; gap: 4px;
        }
        .caster .dot {
          width: 6px; height: 6px; border-radius: 50%; background: var(--brand);
          animation: caster 1.2s infinite ease-in-out;
        }
        .caster .dot:nth-child(2) { animation-delay: 0.16s; }
        .caster .dot:nth-child(3) { animation-delay: 0.32s; }
        @keyframes caster {
          0%, 60%, 100% { transform: translateY(0); opacity: 0.45; }
          30% { transform: translateY(-4px); opacity: 1; }
        }

        .meta-tag {
          margin-top: 10px; padding-top: 8px; border-top: 1px dashed var(--border-soft);
          font-size: 11.5px; color: var(--text-muted);
        }

        .composer {
          display: flex; gap: 10px; align-items: flex-end;
          margin-top: 14px; padding: 12px 14px;
          background: var(--surface); border: 1px solid var(--border);
          border-radius: var(--r-lg); box-shadow: var(--shadow-sm);
        }
        .composer .ant-input { border-radius: var(--r-md); resize: none; font-size: 14px; border: none; box-shadow: none; }
        .composer .ant-input:focus { box-shadow: none; }
        .composer .ant-btn { border-radius: var(--r-md); height: 40px; min-width: 88px; font-weight: 500; }
      `}</style>

      <div className="chat-toolbar">
        <div className="quick-pills">
          <span style={{ fontSize: 13, color: 'var(--text-3)', fontWeight: 600, marginRight: 4, display: 'inline-flex', alignItems: 'center', gap: 6 }}>
            <BulbOutlined /> 快捷提问
          </span>
          {QUICK_QUESTIONS.map(q => (
            <span key={q} className="pill" onClick={() => !loading && handleSend(q)}>{q}</span>
          ))}
        </div>
      </div>

      {llmHint && (
        <Alert
          type={llmOn ? 'success' : 'info'}
          message={llmHint}
          showIcon
          style={{ marginBottom: 12, borderRadius: 10, border: '1px solid var(--border)' }}
          className="no-print"
        />
      )}

      <div className="msg-list">
        {messages.map((msg, i) => {
          const isLastAgentStreaming =
            loading && msg.role === 'agent' && i === messages.length - 1 && !msg.content;
          return (
            <div key={i} className={`row ${msg.role === 'user' ? 'user' : ''}`}>
              <div className={`avatar ${msg.role === 'agent' ? 'agent' : 'user'}`}>
                {msg.role === 'agent' ? <RobotOutlined /> : <UserOutlined />}
              </div>
              <div className={`bubble ${msg.role === 'agent' ? 'agent' : 'user'}`}>
                {isLastAgentStreaming ? (
                  <span className="caster"><span className="dot" /><span className="dot" /><span className="dot" /></span>
                ) : (
                  <MarkdownView>{msg.content}</MarkdownView>
                )}
                {msg.meta && <div className="meta-tag">{msg.meta}</div>}
              </div>
            </div>
          );
        })}
        <div ref={messagesEndRef} />
      </div>

      <div className="composer">
        <TextArea
          value={input}
          onChange={e => setInput(e.target.value)}
          onPressEnter={e => {
            if (!e.shiftKey) { e.preventDefault(); handleSend(); }
          }}
          placeholder="输入你的问题。例如:机构ID 查详情 / 高风险 / 最低分 / 差值占比 / 总体情况"
          rows={2}
          style={{ flex: 1 }}
          disabled={loading}
          autoSize={{ minRows: 2, maxRows: 6 }}
        />
        {loading ? (
          <Button danger icon={<StopOutlined />} onClick={handleStop}>停止</Button>
        ) : (
          <Button type="primary" icon={<SendOutlined />} onClick={() => handleSend()} disabled={!input.trim()}>
            发送
          </Button>
        )}
      </div>
    </div>
  );
}