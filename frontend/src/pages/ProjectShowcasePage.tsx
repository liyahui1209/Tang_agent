import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, Row, Col, Button, Tag, Statistic, Divider, Avatar, Input, message } from 'antd';
import {
  TrophyOutlined, HeartOutlined, MessageOutlined, ShareAltOutlined,
  CheckCircleOutlined, ClockCircleOutlined, DatabaseOutlined,
  BarChartOutlined, RobotOutlined, FileTextOutlined,
  ArrowRightOutlined, StarOutlined, LikeOutlined,
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';

interface Comment {
  id: number;
  content: string;
  time: string;
  avatar: string;
}

const features = [
  {
    icon: <DatabaseOutlined style={{ fontSize: 28 }} />,
    title: '数据上传',
    desc: '支持 Excel/CSV 拖拽上传，自动识别列名映射',
    color: '#0e7c86',
  },
  {
    icon: <CheckCircleOutlined style={{ fontSize: 28 }} />,
    title: '质控校验',
    desc: '5 类校验规则，逐行扫描数据质量问题',
    color: '#16a34a',
  },
  {
    icon: <BarChartOutlined style={{ fontSize: 28 }} />,
    title: '指标测算',
    desc: '9 项指标 Pandas 确定性计算，分位档评分',
    color: '#d97706',
  },
  {
    icon: <RobotOutlined style={{ fontSize: 28 }} />,
    title: 'Agent 对话',
    desc: '智能解读得分、扣分原因、风险状况',
    color: '#722ed1',
  },
  {
    icon: <TrophyOutlined style={{ fontSize: 28 }} />,
    title: '机构画像',
    desc: '雷达图展示、得分构成、风险等级评估',
    color: '#0891b2',
  },
  {
    icon: <FileTextOutlined style={{ fontSize: 28 }} />,
    title: '报告生成',
    desc: 'Markdown 报告一键生成，支持复制导出',
    color: '#dc2626',
  },
];

const testimonials = [
  { name: '张医生', role: '社区医院医保负责人', content: '这个系统帮我们节省了大量人工核算时间，评分口径非常清晰！' },
  { name: '李主任', role: '医保经办部门', content: '指标计算透明可追溯，机构沟通成本降低了很多。' },
  { name: '王院长', role: '医共体负责人', content: '风险预警功能很实用，能及时发现问题。' },
];

const stats = [
  { label: '参评机构', value: 547, suffix: '家', icon: <TrophyOutlined /> },
  { label: '入库记录', value: 11000, suffix: '条', icon: <DatabaseOutlined /> },
  { label: '平均得分', value: 77.1, suffix: '分', icon: <BarChartOutlined /> },
  { label: '风险识别', value: 18, suffix: '家高危', icon: <HeartOutlined /> },
];

const workflowSteps = [
  { icon: <DatabaseOutlined />, title: '数据上传', desc: 'Excel/CSV 导入' },
  { icon: <CheckCircleOutlined />, title: '质控校验', desc: '5 类规则扫描' },
  { icon: <BarChartOutlined />, title: '指标测算', desc: '9 项指标评分' },
  { icon: <RobotOutlined />, title: 'Agent 对话', desc: '智能解读分析' },
  { icon: <FileTextOutlined />, title: '报告生成', desc: 'Markdown 导出' },
];

export default function ProjectShowcasePage() {
  const [likes, setLikes] = useState(128);
  const [comments, setComments] = useState<Comment[]>([]);
  const [newComment, setNewComment] = useState('');
  const [votes, setVotes] = useState({ excel: 45, csv: 28, api: 15 });
  const [isLiked, setIsLiked] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const saved = localStorage.getItem('tangce_showcase_comments');
    if (saved) setComments(JSON.parse(saved));
  }, []);

  useEffect(() => {
    localStorage.setItem('tangce_showcase_comments', JSON.stringify(comments));
  }, [comments]);

  const handleLike = () => {
    setIsLiked(!isLiked);
    setLikes(prev => isLiked ? prev - 1 : prev + 1);
    message.success(isLiked ? '已取消点赞' : '感谢点赞！');
  };

  const handleComment = () => {
    if (!newComment.trim()) {
      message.warning('请输入评论内容');
      return;
    }
    const comment = {
      id: Date.now(),
      content: newComment,
      time: new Date().toLocaleString('zh-CN'),
      avatar: `https://api.dicebear.com/7.x/avataaars/svg?seed=${Date.now()}`,
    };
    setComments([comment, ...comments]);
    setNewComment('');
    message.success('评论已提交');
  };

  const handleVote = (type: 'excel' | 'csv' | 'api') => {
    setVotes(prev => ({ ...prev, [type]: prev[type] + 1 }));
    message.success('投票成功！');
  };

  const voteTotal = votes.excel + votes.csv + votes.api;

  const voteOption = {
    tooltip: { trigger: 'item', formatter: '{b}: {c} 票 ({d}%)' },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      label: { formatter: '{b}\n{c}票' },
      data: [
        { value: votes.excel, name: 'Excel', itemStyle: { color: '#0e7c86' } },
        { value: votes.csv, name: 'CSV', itemStyle: { color: '#16a34a' } },
        { value: votes.api, name: 'API', itemStyle: { color: '#d97706' } },
      ],
    }],
  };

  const scoreDistOption = {
    title: { text: '机构得分分布', left: 'center', textStyle: { fontSize: 14, color: '#4b5563' } },
    tooltip: { trigger: 'axis' },
    grid: { top: 40, left: 30, right: 20, bottom: 30 },
    xAxis: {
      type: 'category',
      data: ['<40', '40-50', '50-60', '60-70', '70-80', '80-90', '90-100'],
      axisLabel: { fontSize: 11 },
    },
    yAxis: { type: 'value', name: '机构数' },
    series: [{
      type: 'bar',
      data: [5, 13, 35, 89, 156, 178, 71],
      itemStyle: {
        borderRadius: [4, 4, 0, 0],
        color: (p: { dataIndex: number }) => {
          const colors = ['#dc2626', '#dc2626', '#d97706', '#d97706', '#0e7c86', '#16a34a', '#16a34a'];
          return colors[p.dataIndex] || '#0e7c86';
        },
      },
    }],
  };

  return (
    <div className="showcase-page">
      <div className="hero-section">
        <div className="hero-content">
          <div className="hero-badge">
            <Tag color="blue">模法学院 S4 参赛项目</Tag>
          </div>
          <h1 className="hero-title">糖策 Agent</h1>
          <h2 className="hero-subtitle">糖尿病门特按人头总额付费考核与结算智能体</h2>
          <p className="hero-desc">将天津市糖尿病门特按人头总额付费的年度考核结算流程，从传统 Excel 人工核查转化为标准化、可计算、可解释的智能体工作流。</p>
          <div className="hero-actions">
            <Button type="primary" size="large" icon={<ArrowRightOutlined />} onClick={() => navigate('/dashboard')}>
              立即体验
            </Button>
            <Button size="large" icon={<ShareAltOutlined />}>
              分享项目
            </Button>
          </div>
          <div className="hero-stats">
            {stats.map((stat, idx) => (
              <div key={idx} className="hero-stat-item">
                <div className="hero-stat-icon">{stat.icon}</div>
                <div className="hero-stat-info">
                  <div className="hero-stat-value">{stat.value}</div>
                  <div className="hero-stat-label">{stat.label}{stat.suffix}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="hero-visual">
          <div className="workflow-card">
            <div className="workflow-title">智能体工作流</div>
            <div className="workflow-steps">
              {workflowSteps.map((step, idx) => (
                <div key={idx} className="workflow-step">
                  <div className="workflow-step-icon">{step.icon}</div>
                  <div className="workflow-step-info">
                    <div className="workflow-step-title">{step.title}</div>
                    <div className="workflow-step-desc">{step.desc}</div>
                  </div>
                  {idx < workflowSteps.length - 1 && (
                    <div className="workflow-arrow"><ArrowRightOutlined /></div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="section">
        <div className="section-header">
          <h2>核心功能</h2>
          <p>全栈 MVP + 确定性管线 + Agent 增强</p>
        </div>
        <Row gutter={[16, 16]}>
          {features.map((feat, idx) => (
            <Col xs={24} sm={12} md={8} key={idx}>
              <Card className="feature-card" hoverable>
                <div className="feature-icon" style={{ backgroundColor: feat.color + '15', color: feat.color }}>
                  {feat.icon}
                </div>
                <h3>{feat.title}</h3>
                <p>{feat.desc}</p>
              </Card>
            </Col>
          ))}
        </Row>
      </div>

      <div className="section">
        <div className="section-header">
          <h2>考核数据分析</h2>
          <p>547 家机构考核结果可视化</p>
        </div>
        <Row gutter={16}>
          <Col xs={24} lg={16}>
            <Card className="app-card">
              <ReactECharts option={scoreDistOption} style={{ height: 320 }} />
            </Card>
          </Col>
          <Col xs={24} lg={8}>
            <Card className="app-card">
              <div className="stat-grid">
                <div className="stat-item">
                  <Statistic title="低风险" value={275} suffix="家" valueStyle={{ color: '#16a34a' }} />
                </div>
                <div className="stat-item">
                  <Statistic title="中风险" value={254} suffix="家" valueStyle={{ color: '#d97706' }} />
                </div>
                <div className="stat-item">
                  <Statistic title="高风险" value={18} suffix="家" valueStyle={{ color: '#dc2626' }} />
                </div>
              </div>
              <Divider style={{ margin: '16px 0' }} />
              <div className="policy-brief">
                <ClockCircleOutlined style={{ color: '#0e7c86', marginRight: 8 }} />
                <span><strong>政策依据：</strong>《2025 医保协议年度天津市糖尿病门特按人头总额付费考核评价方案》</span>
              </div>
            </Card>
          </Col>
        </Row>
      </div>

      <div className="section">
        <div className="section-header">
          <h2>用户反馈</h2>
          <p>来自一线用户的真实评价</p>
        </div>
        <Row gutter={[16, 16]}>
          {testimonials.map((t, idx) => (
            <Col xs={24} md={8} key={idx}>
              <Card className="testimonial-card">
                <div className="testimonial-content">
                  <StarOutlined style={{ color: '#fbbf24', marginRight: 4 }} />
                  <StarOutlined style={{ color: '#fbbf24', marginRight: 4 }} />
                  <StarOutlined style={{ color: '#fbbf24', marginRight: 4 }} />
                  <StarOutlined style={{ color: '#fbbf24', marginRight: 4 }} />
                  <StarOutlined style={{ color: '#fbbf24' }} />
                </div>
                <p className="testimonial-text">{t.content}</p>
                <div className="testimonial-author">
                  <Avatar src={`https://api.dicebear.com/7.x/avataaars/svg?seed=${t.name}`} />
                  <div>
                    <div className="author-name">{t.name}</div>
                    <div className="author-role">{t.role}</div>
                  </div>
                </div>
              </Card>
            </Col>
          ))}
        </Row>
      </div>

      <div className="section">
        <div className="section-header">
          <h2>互动投票</h2>
          <p>您更喜欢哪种数据导入方式？</p>
        </div>
        <Row gutter={16}>
          <Col xs={24} lg={12}>
            <Card className="vote-card">
              <ReactECharts option={voteOption} style={{ height: 260 }} />
              <div className="vote-total">共 {voteTotal} 票</div>
            </Card>
          </Col>
          <Col xs={24} lg={12}>
            <Card className="vote-options">
              <div className="vote-option" onClick={() => handleVote('excel')}>
                <div className="vote-icon" style={{ backgroundColor: '#0e7c8620', color: '#0e7c86' }}>
                  <DatabaseOutlined />
                </div>
                <div className="vote-info">
                  <div className="vote-title">Excel 文件上传</div>
                  <div className="vote-desc">支持 .xlsx 格式，自动列名映射</div>
                </div>
                <div className="vote-bar">
                  <div className="vote-bar-fill" style={{ width: `${(votes.excel / voteTotal) * 100}%`, backgroundColor: '#0e7c86' }} />
                </div>
                <div className="vote-count">{votes.excel} 票</div>
              </div>
              <div className="vote-option" onClick={() => handleVote('csv')}>
                <div className="vote-icon" style={{ backgroundColor: '#16a34a20', color: '#16a34a' }}>
                  <FileTextOutlined />
                </div>
                <div className="vote-info">
                  <div className="vote-title">CSV 文件上传</div>
                  <div className="vote-desc">轻量级格式，快速导入</div>
                </div>
                <div className="vote-bar">
                  <div className="vote-bar-fill" style={{ width: `${(votes.csv / voteTotal) * 100}%`, backgroundColor: '#16a34a' }} />
                </div>
                <div className="vote-count">{votes.csv} 票</div>
              </div>
              <div className="vote-option" onClick={() => handleVote('api')}>
                <div className="vote-icon" style={{ backgroundColor: '#d9770620', color: '#d97706' }}>
                  <ShareAltOutlined />
                </div>
                <div className="vote-info">
                  <div className="vote-title">API 接口对接</div>
                  <div className="vote-desc">支持 REST API，系统集成</div>
                </div>
                <div className="vote-bar">
                  <div className="vote-bar-fill" style={{ width: `${(votes.api / voteTotal) * 100}%`, backgroundColor: '#d97706' }} />
                </div>
                <div className="vote-count">{votes.api} 票</div>
              </div>
            </Card>
          </Col>
        </Row>
      </div>

      <div className="section">
        <div className="section-header">
          <h2>评论互动</h2>
          <p>分享您对项目的看法</p>
        </div>
        <Card className="comment-card">
          <div className="comment-input">
            <Avatar src="https://api.dicebear.com/7.x/avataaars/svg?seed=visitor" />
            <Input
              value={newComment}
              onChange={(e) => setNewComment(e.target.value)}
              placeholder="发表评论..."
              onPressEnter={handleComment}
              style={{ flex: 1, margin: '0 12px' }}
            />
            <Button type="primary" onClick={handleComment}>提交</Button>
          </div>
          <Divider />
          <div className="comment-list">
            {comments.length === 0 ? (
              <div className="empty-comments">
                <MessageOutlined style={{ fontSize: 48, color: '#d1d5db', marginBottom: 12 }} />
                <p>暂无评论，快来发表第一条吧！</p>
              </div>
            ) : (
              comments.map((c) => (
                <div key={c.id} className="comment-item">
                  <Avatar src={c.avatar} />
                  <div className="comment-body">
                    <div className="comment-header">
                      <span className="comment-user">访客</span>
                      <span className="comment-time">{c.time}</span>
                    </div>
                    <p>{c.content}</p>
                  </div>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>

      <div className="footer-actions">
        <Button
          icon={<LikeOutlined />}
          onClick={handleLike}
          style={{ marginRight: 16, borderColor: isLiked ? '#0e7c86' : undefined, color: isLiked ? '#0e7c86' : undefined }}
        >
          {isLiked ? '已点赞' : '点赞'} ({likes})
        </Button>
        <Button icon={<MessageOutlined />}>评论 ({comments.length})</Button>
        <Button icon={<ShareAltOutlined />}>分享</Button>
      </div>

      <style>{`
        .showcase-page {
          min-height: 100vh;
          background: linear-gradient(135deg, #f5f7fa 0%, #e8f4f5 100%);
        }
        
        .hero-section {
          background: linear-gradient(135deg, #0e7c86 0%, #096068 100%);
          padding: 60px 30px;
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 40px;
          color: white;
        }
        
        .hero-content {
          flex: 1;
          min-width: 300px;
        }
        
        .hero-badge {
          margin-bottom: 16px;
        }
        
        .hero-title {
          font-size: 42px;
          font-weight: 700;
          margin: 0 0 8px 0;
        }
        
        .hero-subtitle {
          font-size: 18px;
          opacity: 0.95;
          margin: 0 0 16px 0;
        }
        
        .hero-desc {
          font-size: 14px;
          opacity: 0.9;
          line-height: 1.8;
          margin: 0 0 24px 0;
          max-width: 600px;
        }
        
        .hero-actions {
          display: flex;
          gap: 12px;
          flex-wrap: wrap;
          margin-bottom: 32px;
        }
        
        .hero-stats {
          display: flex;
          gap: 32px;
          flex-wrap: wrap;
        }
        
        .hero-stat-item {
          display: flex;
          align-items: center;
          gap: 10px;
        }
        
        .hero-stat-icon {
          width: 44px;
          height: 44px;
          border-radius: 12px;
          background: rgba(255,255,255,0.15);
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 20px;
        }
        
        .hero-stat-info {
          display: flex;
          flex-direction: column;
        }
        
        .hero-stat-value {
          font-size: 20px;
          font-weight: 700;
        }
        
        .hero-stat-label {
          font-size: 12px;
          opacity: 0.85;
        }
        
        .hero-visual {
          flex-shrink: 0;
        }
        
        .workflow-card {
          background: white;
          border-radius: 16px;
          padding: 28px;
          box-shadow: 0 10px 40px rgba(0,0,0,0.2);
          min-width: 320px;
        }

        .workflow-title {
          font-size: 16px;
          font-weight: 600;
          color: #1f2a37;
          margin-bottom: 20px;
          text-align: center;
        }

        .workflow-steps {
          display: flex;
          flex-direction: column;
          gap: 14px;
        }

        .workflow-step {
          display: flex;
          align-items: center;
          gap: 12px;
          position: relative;
        }

        .workflow-step-icon {
          width: 40px;
          height: 40px;
          border-radius: 10px;
          background: #e6f4f5;
          color: #0e7c86;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 18px;
          flex-shrink: 0;
        }

        .workflow-step-info {
          flex: 1;
        }

        .workflow-step-title {
          font-size: 14px;
          font-weight: 600;
          color: #1f2a37;
          line-height: 1.3;
        }

        .workflow-step-desc {
          font-size: 12px;
          color: #6b7280;
          line-height: 1.4;
        }

        .workflow-arrow {
          position: absolute;
          right: -6px;
          top: 50%;
          transform: translateY(-50%);
          color: #0e7c86;
          font-size: 12px;
          opacity: 0.5;
        }
        
        .section {
          padding: 48px 30px;
          max-width: 1200px;
          margin: 0 auto;
        }
        
        .section-header {
          text-align: center;
          margin-bottom: 32px;
        }
        
        .section-header h2 {
          font-size: 28px;
          font-weight: 600;
          color: #1f2a37;
          margin: 0 0 8px 0;
        }
        
        .section-header p {
          font-size: 14px;
          color: #6b7280;
          margin: 0;
        }
        
        .feature-card {
          height: 100%;
          border-radius: 16px;
          border: none;
          box-shadow: 0 2px 8px rgba(15,23,42,0.06);
          transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .feature-card:hover {
          transform: translateY(-4px);
          box-shadow: 0 8px 24px rgba(15,23,42,0.1);
        }
        
        .feature-icon {
          width: 64px;
          height: 64px;
          border-radius: 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          margin-bottom: 16px;
        }
        
        .feature-card h3 {
          font-size: 16px;
          font-weight: 600;
          color: #1f2a37;
          margin: 0 0 8px 0;
        }
        
        .feature-card p {
          font-size: 13px;
          color: #6b7280;
          line-height: 1.6;
          margin: 0;
        }
        
        .stat-grid {
          display: flex;
          flex-direction: column;
          gap: 16px;
        }
        
        .stat-item {
          padding: 12px;
          background: #f8fafc;
          border-radius: 10px;
        }
        
        .policy-brief {
          font-size: 13px;
          color: #4b5563;
          line-height: 1.6;
        }
        
        .testimonial-card {
          border-radius: 16px;
          border: none;
          box-shadow: 0 2px 8px rgba(15,23,42,0.06);
        }
        
        .testimonial-content {
          margin-bottom: 12px;
        }
        
        .testimonial-text {
          font-size: 14px;
          color: #4b5563;
          line-height: 1.6;
          margin: 0 0 16px 0;
          min-height: 60px;
        }
        
        .testimonial-author {
          display: flex;
          align-items: center;
          gap: 12px;
        }
        
        .author-name {
          font-size: 14px;
          font-weight: 600;
          color: #1f2a37;
        }
        
        .author-role {
          font-size: 12px;
          color: #6b7280;
        }
        
        .vote-card {
          border-radius: 16px;
          border: none;
          box-shadow: 0 2px 8px rgba(15,23,42,0.06);
        }
        
        .vote-total {
          text-align: center;
          font-size: 13px;
          color: #6b7280;
          margin-top: 8px;
        }
        
        .vote-options {
          border-radius: 16px;
          border: none;
          box-shadow: 0 2px 8px rgba(15,23,42,0.06);
          padding: 8px 0;
        }
        
        .vote-option {
          padding: 16px;
          border-radius: 12px;
          margin: 0 8px;
          cursor: pointer;
          transition: background 0.2s;
        }
        
        .vote-option:hover {
          background: #f8fafc;
        }
        
        .vote-icon {
          width: 48px;
          height: 48px;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 22px;
          margin-bottom: 12px;
        }
        
        .vote-title {
          font-size: 14px;
          font-weight: 600;
          color: #1f2a37;
          margin-bottom: 4px;
        }
        
        .vote-desc {
          font-size: 12px;
          color: #6b7280;
          margin-bottom: 12px;
        }
        
        .vote-bar {
          height: 6px;
          background: #e5e7eb;
          border-radius: 3px;
          overflow: hidden;
          margin-bottom: 8px;
        }
        
        .vote-bar-fill {
          height: 100%;
          border-radius: 3px;
          transition: width 0.3s;
        }
        
        .vote-count {
          font-size: 12px;
          color: #9ca3af;
          text-align: right;
        }
        
        .comment-card {
          border-radius: 16px;
          border: none;
          box-shadow: 0 2px 8px rgba(15,23,42,0.06);
        }
        
        .comment-input {
          display: flex;
          align-items: center;
          gap: 12px;
        }
        
        .comment-list {
          max-height: 400px;
          overflow-y: auto;
        }
        
        .comment-item {
          display: flex;
          gap: 12px;
          padding: 16px 0;
          border-bottom: 1px solid #f3f4f6;
        }
        
        .comment-item:last-child {
          border-bottom: none;
        }
        
        .comment-body {
          flex: 1;
        }
        
        .comment-header {
          display: flex;
          gap: 12px;
          margin-bottom: 8px;
        }
        
        .comment-user {
          font-size: 13px;
          font-weight: 600;
          color: #1f2a37;
        }
        
        .comment-time {
          font-size: 12px;
          color: #9ca3af;
        }
        
        .comment-body p {
          font-size: 14px;
          color: #4b5563;
          line-height: 1.6;
          margin: 0;
        }
        
        .empty-comments {
          text-align: center;
          padding: 40px;
          color: #6b7280;
        }
        
        .footer-actions {
          display: flex;
          justify-content: center;
          gap: 16px;
          padding: 32px;
        }
        
        @media (max-width: 768px) {
          .hero-title {
            font-size: 28px;
          }
          .hero-subtitle {
            font-size: 16px;
          }
          .hero-section {
            flex-direction: column;
            text-align: center;
          }
          .hero-stats {
            justify-content: center;
          }
        }
      `}</style>
    </div>
  );
}
