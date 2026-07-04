# 糖策 Agent — 技术设计规格书

**版本：** v1.0  
**日期：** 2026-06-18  
**比赛：** 模法学院 S4 - 医保智能体开发专场  
**提交截止：** 2026-06-27

---

## 1. 项目概述

### 1.1 一句话定位

将糖尿病门特按人头总额付费的考核结算流程，从 Excel 人工操作转化为标准化的智能体工作流。

### 1.2 核心策略

采用**全栈 MVP + 预生成 Agent**策略：6 个页面全部实现，后端指标计算完整走 Python 确定性逻辑，Agent 对话用规则驱动的查询 + 模板填充实现（非实时大模型调用），确保演示流畅不翻车。

### 1.3 不做什么

- 不做真实医保系统直连
- 不上传真实敏感个人数据
- 不做正式资金拨付审批
- 不做全病种扩展
- Agent 对话不做实时大模型调用（MVP 阶段）

---

## 2. 技术选型

| 层级 | 技术 | 理由 |
|------|------|------|
| 前端框架 | React 18 + TypeScript | 数据密集型后台，Ant Design 表格组件最成熟 |
| UI 组件库 | Ant Design 5.x | ProTable、Descriptions、Statistic 开箱即用 |
| 图表 | ECharts + echarts-for-react | 雷达图、柱状图、仪表盘 |
| 构建工具 | Vite | 比 CRA 快 10x+ |
| 后端框架 | FastAPI (Python 3.10+) | 异步支持、自动 OpenAPI 文档 |
| 数据处理 | Pandas 2.x | 分组聚合、分位数计算、数据校验 |
| ORM | SQLAlchemy 2.x | SQLite 开发 → PostgreSQL 生产，一行配置切换 |
| 开发数据库 | SQLite | 零配置，文件即数据库 |
| 生产数据库 | PostgreSQL | 通过 SQLAlchemy 适配 |
| 文件解析 | openpyxl + csv | Excel/CSV 读取 |
| 大模型 | 国内大模型（预留接口） | TBD，仅报告生成环节可能调用 |

---

## 3. 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                 前端 (React 18 + Ant Design 5)                 │
│                                                              │
│  / → Dashboard    /upload → DataUpload                       │
│  /indicators → IndicatorTable    /orgs/:id → OrgProfile      │
│  /agent → AgentChat    /reports → ReportPreview              │
└────────────────────────┬────────────────────────────────────┘
                         │ REST API (JSON)
                         │ Axios + React Query
┌────────────────────────▼────────────────────────────────────┐
│                   后端 (FastAPI + Pandas)                      │
│                                                              │
│  ┌───────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │ 数据导入  │  │ 规则计算  │  │ Agent    │  │ 报告生成  │  │
│  │ 与质控    │  │ 引擎      │  │ 解释服务  │  │ 服务      │  │
│  │ /upload   │  │ /indicator│  │ /agent   │  │ /reports  │  │
│  └───────────┘  └──────────┘  └──────────┘  └──────────┘  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           SQLAlchemy ORM (SQLite / PostgreSQL)        │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 3.1 核心设计原则

1. **计算与 AI 分离** — 指标计算 100% Python 确定性逻辑，大模型只用于报告生成
2. **配置驱动** — 评分规则、字段映射、校验阈值全部走数据库表/配置文件
3. **计算口径可追溯** — 每个指标得分附带计算步骤和中间值
4. **无状态 API** — 后端无 Session，前端通过 React Query 管理状态

### 3.2 数据流

```
CSV/Excel上传 → 列名自动识别 → 用户确认字段映射 → Pandas校验清洗
                                                      ↓
                                              SQLite 存储
                                                      ↓
                              规则引擎逐机构计算指标 → 评分排名
                                                      ↓
                              Agent解释(规则查询+模板) → 报告生成
```

---

## 4. 数据库设计

### 4.1 输入数据表（用户上传）

#### patient_profile — 患者档案

```sql
CREATE TABLE patient_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_session_id INTEGER NOT NULL,
    patient_id VARCHAR(50) NOT NULL,
    age INTEGER,
    gender VARCHAR(10),
    insured_type VARCHAR(50),
    org_id VARCHAR(50) NOT NULL,
    is_elderly BOOLEAN DEFAULT FALSE,        -- 是否 ≥65岁
    complex_disease_count INTEGER DEFAULT 0, -- 同期有效认定门特病种数
    is_diabetes_outpatient BOOLEAN DEFAULT FALSE -- 是否糖尿病门特就诊患者
);
```

#### contract_records — 签约记录

```sql
CREATE TABLE contract_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_session_id INTEGER NOT NULL,
    patient_id VARCHAR(50) NOT NULL,
    org_id VARCHAR(50) NOT NULL,
    contract_start_date DATE,
    contract_end_date DATE,
    is_active BOOLEAN DEFAULT TRUE,
    service_months INTEGER DEFAULT 0
);
```

#### health_upload_records — 健康管理上传记录

```sql
CREATE TABLE health_upload_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_session_id INTEGER NOT NULL,
    record_id VARCHAR(50),
    patient_id VARCHAR(50) NOT NULL,
    org_id VARCHAR(50) NOT NULL,
    event_type VARCHAR(50),          -- 管理事项类型
    event_date DATE,                 -- 业务发生日期
    upload_date DATE,                -- 数据上传日期
    required_item_count INTEGER DEFAULT 0,
    uploaded_item_count INTEGER DEFAULT 0
);
```

#### lab_results — 检验结果

```sql
CREATE TABLE lab_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_session_id INTEGER NOT NULL,
    patient_id VARCHAR(50) NOT NULL,
    org_id VARCHAR(50) NOT NULL,
    lab_date DATE,
    hba1c FLOAT,          -- 糖化血红蛋白
    creatinine FLOAT,     -- 肌酐
    ldl_c FLOAT,          -- 低密度脂蛋白胆固醇
    source_record_id VARCHAR(50)
);
```

#### claim_items — 医保申报记录

```sql
CREATE TABLE claim_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_session_id INTEGER NOT NULL,
    claim_id VARCHAR(50),
    patient_id VARCHAR(50) NOT NULL,
    org_id VARCHAR(50) NOT NULL,
    claim_date DATE,
    item_category VARCHAR(100),
    item_name VARCHAR(200),
    claim_count INTEGER DEFAULT 0
);
```

#### assessment_rules — 考核规则配置

```sql
CREATE TABLE assessment_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    indicator_code VARCHAR(50) NOT NULL,     -- 指标编码
    indicator_name VARCHAR(100) NOT NULL,    -- 指标名称
    category VARCHAR(50),                    -- 分类：satisfaction / health_management / additional
    weight DECIMAL(5,4),                     -- 权重
    scoring_method VARCHAR(50),              -- 评分方法：quantile / median_correct / threshold
    threshold_config JSON,                   -- 阈值配置 JSON
    max_score DECIMAL(5,2),                  -- 满分
    explanation_template TEXT                -- 解释模板
);
```

### 4.2 系统内部表

#### upload_sessions — 上传批次

```sql
CREATE TABLE upload_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_name VARCHAR(200),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending',  -- pending / processing / done / error
    file_count INTEGER DEFAULT 0,
    total_patients INTEGER DEFAULT 0,
    total_orgs INTEGER DEFAULT 0
);
```

#### field_mappings — 字段映射

```sql
CREATE TABLE field_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_session_id INTEGER NOT NULL,
    table_name VARCHAR(50) NOT NULL,
    source_column VARCHAR(200) NOT NULL,   -- 原始列名
    target_field VARCHAR(100) NOT NULL,    -- 标准字段名
    is_matched BOOLEAN DEFAULT FALSE,      -- 是否自动匹配
    user_confirmed BOOLEAN DEFAULT FALSE
);
```

#### qc_results — 质控结果

```sql
CREATE TABLE qc_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_session_id INTEGER NOT NULL,
    table_name VARCHAR(50),
    record_id VARCHAR(50),
    field_name VARCHAR(100),
    issue_type VARCHAR(50),     -- missing / out_of_range / date_error / consistency_error
    issue_detail TEXT,
    severity VARCHAR(20)        -- error / warning / info
);
```

#### indicator_results — 指标计算结果

```sql
CREATE TABLE indicator_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_session_id INTEGER NOT NULL,
    org_id VARCHAR(50) NOT NULL,
    indicator_code VARCHAR(50) NOT NULL,
    raw_value DECIMAL(10,4),           -- 原始计算值
    city_median DECIMAL(10,4),         -- 全市中位数
    corrected_value DECIMAL(10,4),     -- 校正后值
    score DECIMAL(5,2),                -- 得分
    deduction_reason TEXT,             -- 扣分原因
    calculation_detail JSON            -- 计算过程明细
);
```

#### org_assessment_result — 机构考核结果

```sql
CREATE TABLE org_assessment_result (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_session_id INTEGER NOT NULL,
    org_id VARCHAR(50) NOT NULL,
    satisfaction_score DECIMAL(5,2) DEFAULT 0,
    upload_completeness_score DECIMAL(5,2) DEFAULT 0,
    core_quality_score DECIMAL(5,2) DEFAULT 0,
    hba1c_control_score DECIMAL(5,2) DEFAULT 0,
    timeliness_score DECIMAL(5,2) DEFAULT 0,
    diff_ratio_score DECIMAL(5,2) DEFAULT 0,
    additional_score DECIMAL(5,2) DEFAULT 0,
    base_score DECIMAL(5,2) DEFAULT 100,
    final_score DECIMAL(5,2) DEFAULT 0,
    rank INTEGER,
    settlement_suggestion VARCHAR(50),  -- full / partial / hold / protocol_risk
    risk_level VARCHAR(20)              -- low / medium / high / critical
);
```

---

## 5. 核心指标计算口径

### 5.1 短期签约服务时长占比

**定义：** 服务月数 ≤ 阈值（如 6 个月）的签约患者占比。

**计算步骤：**
1. 统计每家机构签约患者总数 N
2. 统计 service_months ≤ T 的患者数 n
3. 机构原始值 = n / N
4. 计算全市中位数 M
5. 校正值 = 原始值 - M（或比值校正）

**评分规则：** 分位数梯度评分。机构值越低（短期签约越少），得分越高。

### 5.2 健康管理数据上传全面性

**定义：** 实际上传完整人次数 / 应上传人次数。

**计算步骤：**
1. 从 health_upload_records 统计每家机构应上传人次数（required_item_count > 0 的记录数）
2. 统计实际上传完整人次数（uploaded_item_count = required_item_count 的记录数）
3. 完整率 = 实际上传完整人次数 / 应上传人次数
4. 按全市分位数梯度评分（如 P90+ → 满分，P50-P90 → 80%分，P50 以下 → 60%分）

### 5.3 核心数据上传质量

**定义：** 三项核心检验值在合理区间的比例。

**合理区间：**
| 指标 | 下限 | 上限 |
|------|------|------|
| 糖化血红蛋白 (hba1c) | 1 | 25 |
| 肌酐 (creatinine) | 1 | 3500 |
| 低密度脂蛋白胆固醇 (ldl_c) | 0 | 20 |

**计算步骤：**
1. 统计每家机构三项核心数据的上传总次数 T
2. 统计在合理区间内的次数 V
3. 质量合格率 = V / T
4. 按全市分位数梯度评分

### 5.4 糖化血红蛋白达标率

**定义：** 质量合格的检验结果中，糖化血红蛋白达标比例。

**达标标准：**
- 普通患者：hba1c ≤ 7.0%
- ≥65 岁或合并 ≥2 种门特病种：hba1c ≤ 7.5%

**计算步骤：**
1. 从 lab_results 取质量合格的 hba1c 记录
2. JOIN patient_profile 判断患者类型
3. 分别判定达标
4. 达标率 = 达标人数 / 应达标总人数
5. 按全市分位数梯度评分

### 5.5 数据上传及时率

**定义：** 业务发生后 31 天内完成上传的比例。

**计算步骤：**
1. 从 health_upload_records 计算每条记录的上传延迟天数 D = upload_date - event_date
2. 及时上传：D ≤ 31 天
3. 及时率 = 及时上传次数 / 应上传总次数
4. 按规则评分

### 5.6 差值占比

**定义：** 机构上传的三项核心数据次数与医保申报中对应项目次数的差异情况。

**计算步骤：**
1. 从 lab_results 统计每家机构每患者三项核心数据上传次数 U
2. 从 claim_items 统计对应诊疗项目申报次数 C
3. 差值 = |U - C|
4. 差值 > 2 的患者占比 P = n(diff > 2) / N

**扣减规则：**
| P 范围 | 处理 |
|--------|------|
| P ≤ 20% | 不扣减 |
| 20% < P ≤ 50% | 相关得分按 P 比例扣减 |
| P > 50% | 上传全面性、核心质量、糖化达标率记 0 分 |

### 5.7 附加评价项

- 老年患者纳入率（≥65 岁患者签约占比）
- 病情复杂患者纳入率（≥2 种门特病种占比）
- 就诊患者纳入率（糖尿病门特就诊占比）

**评分规则：** 附加分直接加在基础分上，总分不超过 100 分。

### 5.8 最终得分计算

```
基础分 = 100
满意度得分 = 基础分 × 0.30 × 满意度指标得分率
健康管理得分 = 基础分 × 0.70 × (各健康管理指标加权得分率)

差值占比扣减：
  - 如 P > 50%：健康管理得分 = 0
  - 如 20% < P ≤ 50%：健康管理得分 = 健康管理得分 × (1 - P)

最终得分 = 满意度得分 + 健康管理得分 + 附加分
最终得分 = min(最终得分, 100)
```

---

## 6. API 设计

### 6.1 数据导入

```
POST /api/upload
  Content-Type: multipart/form-data
  Body: files (多文件上传)
  Response: {
    session_id: int,
    detected_tables: [{table_name, columns[], row_count}],
    field_suggestions: [{source_column, suggested_target_field, confidence}]
  }

POST /api/upload/confirm
  Body: {
    session_id: int,
    mappings: [{table_name, source_column, target_field}]
  }
  Response: { session_id, status, imported_rows: {table_name: count} }
```

### 6.2 数据质控

```
GET /api/qc/{session_id}
  Response: {
    summary: {total_issues, by_severity, by_type},
    details: [{table_name, record_id, field_name, issue_type, issue_detail, severity}]
  }
```

### 6.3 指标计算

```
POST /api/indicators/calculate
  Body: { session_id }
  Response: { status, message }

GET /api/indicators/{session_id}
  Query: ?org_id=xxx  (可选过滤)
  Response: {
    city_summary: {avg_score, median_score, total_orgs},
    org_results: [{org_id, scores{}, final_score, rank, risk_level}],
    indicator_details: [{org_id, indicator_code, raw_value, score, deduction_reason}]
  }
```

### 6.4 机构画像

```
GET /api/orgs/{org_id}
  Query: ?session_id=xxx
  Response: {
    basic_info: {org_id, patient_count, elderly_ratio, ...},
    scores: {各指标得分},
    qc_issues: [{...}],
    trend_data: {各指标同比/环比趋势}
  }
```

### 6.5 Agent 对话（预生成模式）

```
POST /api/agent/ask
  Body: { session_id, question, org_id (可选) }
  Response: {
    answer: str,           -- 回答文本（Markdown）
    supporting_data: {...}, -- 支撑数据
    related_orgs: [...]    -- 相关机构
  }
```

**预生成问答映射：**
| 用户提问模式 | 后端处理逻辑 |
|-------------|-------------|
| "为什么机构X得分低？" | 查 indicator_results → 取扣分项 → 套模板 |
| "哪些机构有风险？" | 查 org_assessment_result WHERE risk_level IN (high, critical) |
| "如果提升及时率到X会怎样？" | 调计算引擎 what-if 模式 → 返回模拟结果 |
| "生成考核报告" | 触发 /api/reports/generate |

### 6.6 报告生成

```
POST /api/reports/generate
  Body: { session_id, report_type: 'gov' | 'org', org_id (optional) }
  Response: { report_id, content (Markdown), generated_at }
```

### 6.7 驾驶舱

```
GET /api/dashboard
  Query: ?session_id=xxx
  Response: {
    total_orgs: int,
    total_patients: int,
    avg_score: float,
    risk_org_count: int,
    qc_issue_count: int,
    settlement_summary: {full, partial, hold},
    top5_orgs: [...],
    bottom5_orgs: [...]
  }
```

---

## 7. 前端组件设计

### 7.1 路由结构

```
/                  → DashboardPage      驾驶舱
/upload            → DataUploadPage     数据导入
/indicators        → IndicatorPage      指标测算
/orgs/:id          → OrgProfilePage     机构画像
/agent             → AgentChatPage      Agent对话
/reports           → ReportPage         报告预览
```

### 7.2 核心组件树

```
App
├── Layout (Ant Design Layout + Sider)
│   ├── SideMenu (导航菜单)
│   └── Content
│       ├── DashboardPage
│       │   ├── StatCardGroup (6个统计卡片)
│       │   ├── ScoreDistributionChart (得分分布柱状图)
│       │   ├── RiskOrgTable (风险机构列表)
│       │   └── SettlementPieChart (结余兑现饼图)
│       │
│       ├── DataUploadPage
│       │   ├── FileDropZone (文件拖拽上传)
│       │   ├── TablePreviewTabs (各表数据预览)
│       │   ├── FieldMappingPanel (字段映射确认)
│       │   └── QCResultPanel (质控结果展示)
│       │
│       ├── IndicatorPage
│       │   ├── RankingTable (机构排名表，AntD Table)
│       │   ├── IndicatorBarChart (各指标得分柱状图)
│       │   └── OrgScoreDetail (点击展开机构分数细节)
│       │
│       ├── OrgProfilePage
│       │   ├── OrgInfoCard (机构基本信息)
│       │   ├── IndicatorRadarChart (指标雷达图)
│       │   ├── ScoreBreakdownTree (得分构成树图)
│       │   └── QCIssueTimeline (质控问题时间线)
│       │
│       ├── AgentChatPage
│       │   ├── ChatMessageList (对话消息列表)
│       │   ├── QuickQuestionChips (预设问题快捷按钮)
│       │   ├── ChatInput (输入框)
│       │   └── SupportingDataCard (支撑数据卡片)
│       │
│       └── ReportPage
│           ├── ReportTypeSelector (医保版/机构版切换)
│           ├── ReportPreview (Markdown渲染预览)
│           └── ExportButton (导出PDF/Word)
```

### 7.3 状态管理

- **React Query (TanStack Query):** 管理所有服务端状态（API 数据获取、缓存、刷新）
- **React Context:** 管理全局状态（当前 session_id、选中机构）
- **组件本地 state:** 表单输入、UI 交互状态

---

## 8. 项目目录结构

```
tangce-agent/
├── frontend/                    # React 前端
│   ├── src/
│   │   ├── pages/
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── DataUploadPage.tsx
│   │   │   ├── IndicatorPage.tsx
│   │   │   ├── OrgProfilePage.tsx
│   │   │   ├── AgentChatPage.tsx
│   │   │   └── ReportPage.tsx
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   │   ├── AppLayout.tsx
│   │   │   │   └── SideMenu.tsx
│   │   │   ├── dashboard/
│   │   │   │   ├── StatCardGroup.tsx
│   │   │   │   └── ScoreDistributionChart.tsx
│   │   │   ├── upload/
│   │   │   │   ├── FileDropZone.tsx
│   │   │   │   ├── FieldMappingPanel.tsx
│   │   │   │   └── QCResultPanel.tsx
│   │   │   ├── indicators/
│   │   │   │   ├── RankingTable.tsx
│   │   │   │   └── IndicatorBarChart.tsx
│   │   │   ├── org/
│   │   │   │   ├── IndicatorRadarChart.tsx
│   │   │   │   └── OrgInfoCard.tsx
│   │   │   ├── agent/
│   │   │   │   ├── ChatMessageList.tsx
│   │   │   │   └── QuickQuestionChips.tsx
│   │   │   └── report/
│   │   │       └── ReportPreview.tsx
│   │   ├── api/
│   │   │   └── index.ts           # Axios 封装 + API 函数
│   │   ├── hooks/
│   │   │   └── useApi.ts          # React Query hooks
│   │   ├── types/
│   │   │   └── index.ts           # TypeScript 类型定义
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
│
├── backend/                     # Python 后端
│   ├── app/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py            # 配置（数据库URL等）
│   │   ├── database.py          # SQLAlchemy 引擎 + Session
│   │   ├── models/              # ORM 模型
│   │   │   ├── __init__.py
│   │   │   ├── input_tables.py  # 6 张输入表模型
│   │   │   └── system_tables.py # 系统内部表模型
│   │   ├── schemas/             # Pydantic Schema
│   │   │   ├── __init__.py
│   │   │   ├── upload.py
│   │   │   ├── indicators.py
│   │   │   ├── agent.py
│   │   │   └── report.py
│   │   ├── routers/             # API 路由
│   │   │   ├── __init__.py
│   │   │   ├── upload.py
│   │   │   ├── indicators.py
│   │   │   ├── orgs.py
│   │   │   ├── agent.py
│   │   │   ├── reports.py
│   │   │   └── dashboard.py
│   │   ├── services/            # 业务逻辑
│   │   │   ├── __init__.py
│   │   │   ├── data_importer.py    # 数据导入 + 字段映射
│   │   │   ├── qc_engine.py        # 数据质控引擎
│   │   │   ├── indicator_engine.py # 指标计算引擎
│   │   │   ├── scoring_engine.py   # 评分引擎
│   │   │   ├── agent_service.py    # Agent 解释服务
│   │   │   └── report_service.py   # 报告生成服务
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── validators.py    # 数据校验工具函数
│   ├── sample_data/             # 脱敏样例数据
│   │   ├── patient_profile.csv
│   │   ├── contract_records.csv
│   │   ├── health_upload_records.csv
│   │   ├── lab_results.csv
│   │   ├── claim_items.csv
│   │   └── assessment_rules.csv
│   ├── requirements.txt
│   └── pyproject.toml
│
└── docs/
    └── superpowers/
        └── specs/
            └── 2026-06-18-tangce-agent-design.md  # 本文档
```

---

## 9. 开发阶段划分

### 阶段 1：基础搭建（Day 1-2）

| 任务 | 产出 |
|------|------|
| 初始化前端项目 (Vite + React + AntD) | 项目骨架、路由、Layout |
| 初始化后端项目 (FastAPI + SQLAlchemy) | 项目骨架、数据库初始化 |
| 创建 6 张输入表 + 系统表的 ORM 模型 | 数据库表就绪 |
| 编写样例数据（3-5 家机构） | 可用的测试数据 |

### 阶段 2：数据管线（Day 3-4）

| 任务 | 产出 |
|------|------|
| 数据导入服务（CSV/Excel 解析 + 字段映射） | 上传 → 识别 → 确认流程 |
| 数据质控引擎（5 类校验规则） | QC 结果输出 |
| 指标计算引擎（7 个核心指标） | 逐机构指标值 |
| 评分引擎（分位数/梯度评分/差值扣减） | 最终得分 + 排名 |

### 阶段 3：前端页面（Day 5-6）

| 任务 | 产出 |
|------|------|
| 驾驶舱页 | 统计卡片 + 图表 + 风险概览 |
| 数据导入页 | 上传 + 映射 + 质控结果 |
| 指标测算页 | 排名表 + 图表 + 展开细节 |
| 机构画像页 | 雷达图 + 得分构成 + 异常清单 |

### 阶段 4：Agent + 报告（Day 7-8）

| 任务 | 产出 |
|------|------|
| Agent 对话页 | 预设问答 + 对话 UI |
| Agent 解释模板（扣分解释、风险识别、what-if） | 预生成回答逻辑 |
| 报告生成服务 | 医保版 + 机构版报告模板 |
| 报告预览页 | Markdown 渲染 + 导出 |

### 阶段 5：收尾优化（Day 9）

| 任务 | 产出 |
|------|------|
| 端到端联调 | 全流程跑通 |
| 录制演示视频 | 3-5 分钟演示 |
| 准备提交文件包 | 代码 + 样例数据 + 文档 |

---

## 10. Agent 预生成回答设计

### 10.1 问答模板结构

```python
AGENT_QA_TEMPLATES = {
    "why_low_score": {
        "patterns": ["为什么.*得分.*低", ".*扣分.*原因"],
        "handler": "explain_low_score",
        "template": """
## {org_id} 考核得分分析

**最终得分：{final_score} 分 | 排名：{rank}/{total_orgs}**

### 主要扣分项：
{deduction_items}

### 与全市对比：
{comparison_table}

### 整改建议：
{improvement_suggestions}
"""
    },
    "risk_orgs": {
        "patterns": ["哪些.*风险", "风险机构"],
        "handler": "list_risk_orgs",
        "template": """
## 风险机构清单

{risk_table}

### 主要风险类型：
{risk_categories}

### 建议措施：
{policy_suggestions}
"""
    },
    "what_if": {
        "patterns": ["如果.*提升.*及时率", "如果.*改善"],
        "handler": "simulate_improvement",
        "template": """
## What-If 模拟分析

**当前值：** {current_value}
**模拟值：** {simulated_value}
**模拟后得分：** {simulated_score} 分
**排名变化：** {rank_change}

{detail_breakdown}
"""
    },
    "generate_report": {
        "patterns": ["生成.*报告", "考核报告"],
        "handler": "trigger_report_generation",
    }
}
```

### 10.2 回答生成流程

```
用户输入 → 正则匹配问题模式 → 确定 handler
                                ↓
         handler 查询 indicator_results / qc_results / org_assessment_result
                                ↓
         填入模板 → 返回 Markdown 回答
```

---

## 11. 演示脚本

按方案书第 10 节的脚本执行，共 8 个步骤：

1. **打开驾驶舱**（30s）— 展示统计卡片、总体情况
2. **上传样例数据**（40s）— 6 个文件拖拽上传，展示字段识别
3. **质控结果**（30s）— 红色高亮异常数据
4. **指标测算**（40s）— 排名表、各机构得分
5. **Agent 解释**（30s）— 点选机构 A，自动弹出扣分解释
6. **Agent 问答**（30s）— 输入"哪些机构影响结余兑现？"
7. **风险输出**（20s）— 展示风险机构列表
8. **生成报告**（30s）— 一键生成，预览医保版报告

总计约 4 分钟演示时间，控制在 3-5 分钟范围内。

---

## 12. 验证标准

按方案书第 12 节验收：

1. ✅ 上传脱敏样例数据 → 完成字段识别和基础校验
2. ✅ 数据校验完成 → 输出每家机构的指标得分和最终得分
3. ✅ 存在异常 → 生成风险提示
4. ✅ 选择机构 → Agent 解释扣分原因
5. ✅ 生成报告 → 输出结构化考核评价报告
6. ✅ 得分 < 50 分 → 提示协议处理风险

---

## 13. 风险与应对

| 风险 | 影响 | 应对 |
|------|------|------|
| 样例数据不真实 | 计算结果不合理 | 手动设计 3-5 家机构数据，模拟真实分布 |
| React 开发速度慢 | 前端页面做不完 | 优先保 4 个核心页面（驾驶舱、指标、Agent、报告），备选 2 个可简化 |
| 指标计算有歧义 | 结果不对 | 先和方案书核对 7 个指标口径，写单元测试验证 |
| 演示录屏翻车 | 比赛失败 | 提前准备好数据，严格按脚本走，不用实时 AI |

---

## 14. 后续扩展规划

同方案书第 13 节，从糖尿病扩展到高血压/慢阻肺/肾病、从考核扩展到预算测算、从年度到月度、从单地区到多地区、从离线到系统对接。
