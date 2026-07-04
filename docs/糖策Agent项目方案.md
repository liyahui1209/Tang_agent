# 糖策 Agent — 整体方案设计与说明

> **版本：** v2.0  
> **日期：** 2026-06-25  
> **比赛：** 模法学院 S4 — 医保智能体开发专场  
> **项目名称：** 糖策 Agent：糖尿病门特按人头总额付费考核与结算智能体

---

## 目录

1. [项目概述](#1-项目概述)
2. [业务背景与目标](#2-业务背景与目标)
3. [目标用户与使用场景](#3-目标用户与使用场景)
4. [系统架构](#4-系统架构)
5. [数据设计](#5-数据设计)
6. [核心指标计算口径](#6-核心指标计算口径)
7. [API 接口设计](#7-api-接口设计)
8. [前端页面设计](#8-前端页面设计)
9. [Agent 智能体设计](#9-agent-智能体设计)
10. [技术栈](#10-技术栈)
11. [部署与运行](#11-部署与运行)
12. [当前状态与实测数据](#12-当前状态与实测数据)
13. [开发路线图](#13-开发路线图)
14. [隐私与合规](#14-隐私与合规)
15. [后续扩展规划](#15-后续扩展规划)

---

## 1. 项目概述

### 1.1 一句话定位

将天津市糖尿病门特按人头总额付费的年度考核结算流程，从传统 Excel 人工核查转化为标准化、可计算、可解释的智能体工作流。

### 1.2 核心策略

采用**全栈 MVP + 确定性管线 + Agent 增强**策略：

- **确定性管线**（不依赖 LLM）：数据上传 → 质控校验 → 指标计算 → 评分排名 → 驾驶舱 → 机构画像 → 报告生成，全部由 Python Pandas 确定性计算，确保结果可追溯、可复现。
- **Agent 增强**（LLM 驱动 + 模板降级）：规则驱动的意图路由 + 模板填充，可接入 DeepSeek 或 Qwen 大模型进行智能解读，LLM 不可用时自动降级为模板渲染，保证服务可用性。

### 1.3 考核方案依据

- 《2025 医保协议年度天津市糖尿病门特按人头总额付费考核评价方案》
- 李佳宁硕士论文《"糖人头"背景下天津市医疗机构糖尿病管理质量评价指标体系构建与实证研究》(天津医科大学, 2026/05)

### 1.4 不做什么

- 不做真实医保系统直连
- 不上传真实敏感个人数据
- 不做正式资金拨付审批
- 不做全病种扩展（MVP 聚焦糖尿病门特）

---

## 2. 业务背景与目标

### 2.1 业务背景

天津市糖尿病门特按人头总额付费是医保支付方式改革的重要实践。医保经办部门需要在每个协议年度结束后，对全市数百家基层医疗机构的健康管理服务质量进行考核评价，考核结果直接关联结余资金兑现。传统做法依赖 Excel 人工核算，存在以下痛点：

1. **计算量大**：547 家机构、数万条记录，多指标交叉计算，手工操作易出错。
2. **口径复杂**：涉及分位数梯度评分、中位数校正、差值占比扣减等统计方法，人工难以标准化。
3. **解释困难**：机构得分及扣分原因需要逐一解释，沟通成本高。
4. **缺乏预警**：风险机构无法及时发现，被动应对。

### 2.2 项目目标

1. **自动化**：将考核测算全流程从 Excel 人工操作转化为自动化管线。
2. **标准化**：确保评分口径一致、可追溯、可审计。
3. **可解释**：Agent 能对机构得分、扣分原因、风险状况给出自然语言解读。
4. **可预警**：自动识别高风险机构，辅助结余资金兑现决策。

---

## 3. 目标用户与使用场景

### 3.1 目标用户

| 用户角色 | 核心需求 |
|---------|---------|
| 医保经办部门 | 年度考核评分、机构排名、结余资金兑现辅助判断 |
| 医共体 / 健康主管机构 | 自查数据质量、理解扣分原因、改进管理服务 |
| 基层医疗机构 | 发现上传不及时、核心指标缺失、糖化达标不足等问题 |

### 3.2 核心场景

1. 医保部门导入脱敏后的糖尿病门特签约和健康管理数据。
2. 系统自动进行字段识别、数据清洗和质量校验。
3. 计算引擎按考核方案计算各机构 9 项指标得分。
4. Agent 解释机构得分、扣分原因和异常风险。
5. 系统生成考核评价报告、整改建议和结余资金兑现参考。

---

## 4. 系统架构

### 4.1 整体架构图

```
┌──────────────────────────────────────────────────────────────┐
│              前端 (React 19 + TypeScript + Ant Design 6)      │
│                                                               │
│  / → Dashboard    /upload → DataUpload                        │
│  /indicators → IndicatorTable    /orgs/:id → OrgProfile       │
│  /agent → AgentChat    /reports → ReportPreview               │
└─────────────────────────┬────────────────────────────────────┘
                          │ REST API (JSON) + SSE (Agent 流式)
                          │ Axios + React Query + Vite Proxy
┌─────────────────────────▼────────────────────────────────────┐
│                   后端 (FastAPI + Pandas)                       │
│                                                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │ 数据上传 │ │ 质控引擎 │ │ 计算引擎 │ │ Agent   │        │
│  │ /upload  │ │  /qc     │ │ /indicator│ │ /agent   │        │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘        │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐                      │
│  │ 驾驶舱   │ │ 机构画像 │ │ 报告生成 │                      │
│  │/dashboard│ │  /orgs    │ │ /reports │                      │
│  └──────────┘ └──────────┘ └──────────┘                      │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐    │
│  │         SQLAlchemy ORM (SQLite / PostgreSQL)          │    │
│  └──────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────┘
```

### 4.2 核心设计原则

1. **计算与 AI 分离**：9 项指标 100% 由 Python Pandas 确定性计算，大模型只负责自然语言解释和报告润色。
2. **配置驱动**：评分规则（阈值、权重、分位档、评分方法）全部存储在 `assessment_rules` 数据库表中，修改规则无需改代码。
3. **计算口径可追溯**：每个指标得分附带原始值、分位档、扣分原因，存入 `indicator_results` 表。
4. **三级降级保障**：Agent 回答链路为「规则路由 → LLM 流式 → 模板渲染」，确保 LLM 不可用时服务不中断。
5. **无状态 API**：后端无 Session 状态，前端通过 React Query 管理服务端状态，通过 SessionContext 管理全局 session_id。

### 4.3 数据流

```
Excel/CSV 上传 → 列名自动映射 → Pandas 清洗解析 → SQLite 入库 (raw_records 单宽表)
                                                           ↓
                                              质控引擎逐行扫描 (qc_results)
                                                           ↓
                                              计算引擎 9 指标 Pandas 计算
                                                           ↓
                                              差值占比扣减 + 加权总分 + 排名
                                                           ↓
                                              存入 indicator_results + org_assessment_results
                                                           ↓
                              ┌─────────────────────────────┼──────────────────────────┐
                              ↓                             ↓                          ↓
                         驾驶舱图表                    机构画像雷达图              Agent 解释 / 报告生成
```

---

## 5. 数据设计

### 5.1 数据库选型

- **开发/演示**：SQLite（零配置，文件即数据库，`tangce_agent.db` ~7.7MB）
- **生产环境**：可通过修改一行配置切换到 PostgreSQL（SQLAlchemy ORM 适配）

### 5.2 表结构总览

```
┌──────────────────────────────────────────────────────────────┐
│                        数据表关系图                            │
│                                                               │
│  upload_sessions (上传批次)                                    │
│       │                                                       │
│       ├── raw_records (单宽表，原始数据 + 预计算标记)           │
│       │                                                       │
│       ├── qc_results (质控异常明细)                            │
│       │                                                       │
│       ├── indicator_results (逐机构 × 指标计算结果)            │
│       │                                                       │
│       └── org_assessment_results (逐机构总评得分 + 排名)       │
│                                                               │
│  assessment_rules (考核规则配置，独立于 Session)                │
└──────────────────────────────────────────────────────────────┘
```

### 5.3 原始数据表 — `raw_records`（单宽表）

将患者档案、签约记录、健康管理上传、检验结果、医保申报五类数据整合为一张宽表，对齐 Excel 的 25+ 列，简化查询和计算。

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PK | 自增主键 |
| `upload_session_id` | INTEGER | 上传批次 ID（索引） |
| `org_id` | VARCHAR(50) | 机构编码（索引） |
| `org_name` | VARCHAR(100) | 机构名称 |
| `patient_id` | VARCHAR(50) | 脱敏患者 ID（索引） |
| `combo_code` | VARCHAR(200) | 套餐编码 |
| `outpatient_disease_codes` | VARCHAR(500) | 门特病种编码（逗号分隔） |
| `contract_start` | DATE | 签约生效日期 |
| `contract_end` | DATE | 签约结束日期 |
| `event_type` | VARCHAR(50) | 管理事项类型 |
| `event_date` | DATE | 业务发生日期（索引） |
| `upload_date` | DATE | 数据上传日期（索引） |
| `patient_record_seq` | INTEGER | 患者记录序号 |
| `required_count` | INTEGER | 应上传关键项数 |
| `uploaded_count` | INTEGER | 实际上传关键项数 |
| `required_total_count` | INTEGER | 应上传总项数 |
| `upload_completeness` | FLOAT | 上传完整率 |
| `hba1c` | FLOAT | 糖化血红蛋白值 |
| `hba1c_valid` | BOOLEAN | 糖化值是否合规 |
| `hba1c_claim_count` | INTEGER | 糖化申报次数 |
| `creatinine` | FLOAT | 肌酐值 |
| `creatinine_valid` | BOOLEAN | 肌酐值是否合规 |
| `creatinine_claim_count` | INTEGER | 肌酐申报次数 |
| `ldl_c` | FLOAT | 低密度脂蛋白胆固醇值 |
| `ldl_c_valid` | BOOLEAN | LDL-C 值是否合规 |
| `ldl_c_claim_count` | INTEGER | LDL-C 申报次数 |
| `age` | INTEGER | 年龄 |

### 5.4 系统表

#### `upload_sessions` — 上传批次

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PK | 自增主键 |
| `session_name` | VARCHAR(200) | 批次名称 |
| `source_file` | VARCHAR(500) | 源文件名 |
| `created_at` | DATETIME | 创建时间 |
| `status` | VARCHAR(20) | pending / qc_done / scored |
| `file_count` | INTEGER | 文件数 |
| `total_records` | INTEGER | 总记录数 |
| `total_orgs` | INTEGER | 机构数 |
| `total_patients` | INTEGER | 患者数 |

#### `qc_results` — 质控结果

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PK | 自增主键 |
| `upload_session_id` | INTEGER | 批次 ID（索引） |
| `org_id` | VARCHAR(50) | 机构编码（索引） |
| `patient_id` | VARCHAR(50) | 患者 ID |
| `record_id` | VARCHAR(50) | 记录 ID |
| `field_name` | VARCHAR(100) | 异常字段 |
| `issue_type` | VARCHAR(50) | 异常类型（索引） |
| `issue_detail` | TEXT | 异常详情 |
| `severity` | VARCHAR(20) | error / warning / info（索引） |

#### `indicator_results` — 指标计算结果

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PK | 自增主键 |
| `upload_session_id` | INTEGER | 批次 ID（索引） |
| `org_id` | VARCHAR(50) | 机构编码（索引） |
| `indicator_code` | VARCHAR(50) | 指标编码（索引） |
| `raw_value` | FLOAT | 原始计算值 |
| `city_median` | FLOAT | 全市中位数 |
| `corrected_value` | FLOAT | 校正后值 |
| `score` | FLOAT | 得分 |
| `deduction_reason` | TEXT | 扣分原因 |
| `calculation_detail` | JSON | 计算过程明细 |

#### `org_assessment_results` — 机构考核结果

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PK | 自增主键 |
| `upload_session_id` | INTEGER | 批次 ID（索引） |
| `org_id` | VARCHAR(50) | 机构编码（索引） |
| `satisfaction_score` | FLOAT | 满意度得分 |
| `upload_completeness_score` | FLOAT | 上传全面性得分 |
| `core_quality_score` | FLOAT | 核心质量得分 |
| `hba1c_control_score` | FLOAT | 糖化达标得分 |
| `timeliness_score` | FLOAT | 及时率得分 |
| `additional_score` | FLOAT | 附加分 |
| `diff_ratio` | FLOAT | 差值占比 |
| `base_score` | FLOAT | 基础分 |
| `final_score` | FLOAT | 最终得分 |
| `rank` | INTEGER | 全市排名 |
| `settlement_suggestion` | VARCHAR(50) | 结余兑现建议 |
| `risk_level` | VARCHAR(20) | 风险等级（索引） |

#### `assessment_rules` — 考核规则配置

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PK | 自增主键 |
| `indicator_code` | VARCHAR(50) | 指标编码（唯一索引） |
| `indicator_name` | VARCHAR(100) | 指标名称 |
| `category` | VARCHAR(50) | 满意度 / 健康管理数据填报 / 附加评价项 |
| `paper_ref` | VARCHAR(50) | 论文指标编号 |
| `weight` | FLOAT | 权重 |
| `max_score` | FLOAT | 满分 |
| `scoring_method` | VARCHAR(50) | 评分方法 |
| `threshold_config` | JSON | 阈值配置（分位点、分数档、方向等） |
| `apply_asymmetry` | BOOLEAN | 是否应用不对称性 |
| `explanation_template` | TEXT | 解释模板 |
| `policy_ref` | TEXT | 政策依据 |

---

## 6. 核心指标计算口径

### 6.1 指标概览

| 编码 | 指标名称 | 类别 | 满分 | 评分方法 |
|------|---------|------|------|---------|
| `satisfaction` | 短期签约服务时长占比 | 满意度 | 100 | 分位档 + 中位数校正 |
| `upload_completeness` | 健康管理数据上传全面性 | 健康管理 | 25 | 分位档 |
| `core_quality` | 健康管理核心数据上传质量 | 健康管理 | 25 | 分位档（三项加和） |
| `hba1c_control` | 糖化血红蛋白达标率 | 健康管理 | 25 | 分位档 + 中位数校正 |
| `timeliness` | 数据上传及时率 | 健康管理 | 25 | 高于均值不扣分 + 分位档 |
| `diff_ratio` | 差值占比 | 健康管理 | — | 差值扣减（不独立计分） |
| `additional_elderly` | 附加-老年患者纳入 | 附加 | 7 | 分位档 |
| `additional_complex` | 附加-病情复杂患者纳入 | 附加 | 6 | 分位档 |
| `additional_visit` | 附加-就诊患者纳入比例 | 附加 | 7 | 分位档 |

### 6.2 各指标计算详情

#### 6.2.1 短期签约服务时长占比（满意度）

**定义：** 考核期内签约患者中，签约时长 ≤ 91 天的天数占比。采用中位数校正避免机构规模差异。

**计算步骤：**
1. 对每位患者，计算其签约期与考核期（2025-04-01 至 2025-12-31）的交集天数。
2. 统计交集天数 ≤ 91 天的累计天数（short_days）和总交集天数（total_days）。
3. 机构原始值 = (short_days + 全市中位数_short_days) / (total_days + 全市中位数_total_days)。
4. 按分位档 [P15, P50, P85, P95] 映射分数 [100, 80, 60, 40, 20]（值越低越好）。

**代码位置：** `backend/app/services/calc_engine.py` → `calc_satisfaction()`

#### 6.2.2 健康管理数据上传全面性

**定义：** 机构实际上传关键数据项数 / 应上传关键数据项数。

**计算步骤：**
1. 按机构汇总 `uploaded_count` 和 `required_count`。
2. 完整率 = uploaded / required。
3. 按分位档 [P5, P15, P50, P85] 映射分数 [5, 10, 15, 20, 25]。

**代码位置：** `backend/app/services/calc_engine.py` → `calc_upload_completeness()`

#### 6.2.3 核心数据上传质量

**定义：** 三项核心检验数据（糖化血红蛋白、肌酐、LDL-C）值在合理区间内的比例之和。

**合理区间：**

| 检验项 | 下限 | 上限 |
|--------|------|------|
| 糖化血红蛋白 (hba1c) | 1.0 | 25.0 |
| 肌酐 (creatinine) | 1.0 | 3500.0 |
| 低密度脂蛋白胆固醇 (ldl_c) | 0.0 | 20.0 |

**计算步骤：**
1. 对每项检验，统计在合理区间内且 `valid` 标记为 True 的记录占比。
2. 三项占比加和（理论最大值 3.0）。
3. 按分位档 [P5, P15, P50, P85] 映射分数 [5, 10, 15, 20, 25]。

**代码位置：** `backend/app/services/calc_engine.py` → `calc_core_quality()`

#### 6.2.4 糖化血红蛋白达标率

**定义：** 质量合格的 HbA1c 记录中，达标的比例。采用差异化阈值。

**达标标准：**
- 普通患者：HbA1c ≤ 7.0%
- ≥65 岁或合并 ≥2 种门特病种：HbA1c ≤ 7.5%

**计算步骤：**
1. 从 `raw_records` 取 HbA1c 非空且 `hba1c_valid=True` 的记录。
2. 根据 `age` 和 `outpatient_disease_codes` 判断患者类型，确定达标阈值。
3. 达标率 = (达标人数 + 全市中位数_达标) / (总人数 + 全市中位数_总数)。
4. 按分位档 [P5, P15, P50, P85] 映射分数 [5, 10, 15, 20, 25]。

**代码位置：** `backend/app/services/calc_engine.py` → `calc_hba1c_control()`

#### 6.2.5 数据上传及时率

**定义：** 业务发生日期后 31 天内完成上传的比例。

**评分规则（特殊处理）：**
- 高于全市均值的机构：不扣分，得满分 25。
- 低于全市均值的机构：按分位档 [P5, P15, P50, P85] 扣分 [0, -5, -10, -15, -25]。

**代码位置：** `backend/app/services/calc_engine.py` → `calc_timeliness()`

#### 6.2.6 差值占比

**定义：** 机构上传的三项核心数据次数与医保申报中对应项目次数的差异情况。

**计算步骤：**
1. 对每位患者，计算 |上传次数 - 申报次数|。
2. 差值 ≥ 2 判定为「不一致」。
3. P = 不一致患者数 / 总患者数。

**扣减规则：**

| P 范围 | 处理方式 |
|--------|---------|
| P ≤ 20% | 不扣减 |
| 20% < P ≤ 50% | 健康管理三项得分 × (1 − P) |
| P > 50% | 上传全面性、核心质量、糖化达标率均记 0 分 |

**代码位置：** `backend/app/services/calc_engine.py` → `calc_diff_ratio()`

#### 6.2.7 附加评价项

三项附加指标均按分位档 [P10, P30, P60, P85] 映射分数：

- **老年患者纳入率**（满分 7）：签约患者中 ≥65 岁的占比。
- **病情复杂患者纳入率**（满分 6）：签约患者中 ≥2 种门特病种的占比。
- **就诊患者纳入比例**（满分 7）：签约患者中糖尿病门特就诊患者的占比。

### 6.3 最终得分计算

```
1. 计算 9 个指标原始值 + 分位档评分

2. 差值占比扣减:
   if P ≤ 0.20: 不扣减
   elif P ≤ 0.50: 上传全面性/核心质量/糖化达标 × (1 - P)
   else: 上传全面性/核心质量/糖化达标 = 0

3. 健康管理填报总分 = 上传全面性 + 核心质量 + 糖化达标 + 及时率

4. 基础分 = 满意度 × 0.30 + 健康管理填报总分 × 0.70

5. 附加分 = 老年 + 复杂 + 就诊

6. 最终得分 = min(基础分 + 附加分, 100)

7. 风险等级:
   - final_score ≥ 80: 低风险 → "正常兑现"
   - 50 ≤ final_score < 80: 中风险 → "兑现比例等于考核分数"
   - final_score < 50: 高风险 → "核减50%激励结余"
```

**代码位置：** `backend/app/services/calc_engine.py` → `calculate_all()`

---

## 7. API 接口设计

### 7.1 接口总览（共 19 个已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| POST | `/api/upload` | 上传 xlsx/csv 文件 |
| GET | `/api/upload/sessions` | 列出所有上传批次 |
| GET | `/api/upload/sessions/{id}` | 批次详情 |
| GET | `/api/upload/sessions/{id}/preview` | 批次前 N 条预览 |
| POST | `/api/upload/sample` | 灌入内置样本数据 |
| POST | `/api/qc/{session_id}` | 运行质控 |
| GET | `/api/qc/{session_id}` | 质控异常列表 |
| GET | `/api/qc/{session_id}/summary` | 质控汇总 |
| POST | `/api/indicators/calculate/{id}` | 运行测算评分 |
| GET | `/api/indicators/{id}` | 机构得分排名 |
| GET | `/api/indicators/{id}/page/{page}` | 分页查询 |
| GET | `/api/indicators/{id}/org/{org_id}` | 单机构指标明细 |
| GET | `/api/dashboard/{session_id}` | 驾驶舱汇总 |
| GET | `/api/orgs/{org_id}` | 机构画像 |
| POST | `/api/reports/generate` | 生成 Markdown 报告 |
| GET | `/api/agent/status` | LLM 配置状态 |
| POST | `/api/agent/ask` | Agent SSE 流式问答 |
| POST | `/api/agent/ask_sync` | Agent 同步问答（调试用） |

### 7.2 典型工作流

```
POST /api/upload              → 上传数据，返回 session_id
POST /api/qc/{session_id}     → 运行质控
POST /api/indicators/calculate/{id} → 运行测算评分
GET  /api/dashboard/{id}      → 查看驾驶舱
GET  /api/indicators/{id}     → 查看排名表
GET  /api/orgs/{org_id}       → 查看机构画像
POST /api/agent/ask           → Agent 对话（SSE 流式）
POST /api/reports/generate    → 生成报告
```

---

## 8. 前端页面设计

### 8.1 路由结构

```
/                  → DashboardPage      驾驶舱
/upload            → DataUploadPage     数据导入
/indicators        → IndicatorPage      指标测算
/orgs/:id          → OrgProfilePage     机构画像
/agent             → AgentChatPage      Agent 对话
/reports           → ReportPage         报告预览
```

### 8.2 页面功能详述

#### 驾驶舱（DashboardPage）

- 6 个统计卡片：参评机构数、签约患者数、平均得分、得分区间、风险分布、结余兑现概览
- ECharts 得分分布柱状图
- ECharts 风险分布饼图
- 机构排名柱状图（Top 10 / Bottom 10）
- 高风险机构列表

#### 数据导入（DataUploadPage）

- 拖拽上传 xlsx/csv，自动识别列名映射
- 一键导入内置样本数据
- Session 切换（支持多批次数据管理）
- 质控 → 测算 3 步骤一键流程
- 数据预览表

#### 指标测算（IndicatorPage）

- 547 家机构排名表（Ant Design Table，支持分页、搜索）
- ECharts 堆叠柱状图（各指标得分构成）
- 统计卡片（平均分、最高分、最低分、中位数）
- 重算按钮

#### 机构画像（OrgProfilePage）

- 机构得分概览（总分、排名、风险等级、兑现建议）
- 质控统计（异常总数、按严重度分布）
- ECharts 雷达图（6 项指标得分）
- ECharts 得分构成饼图
- 指标明细表
- 数据样本表（前 20 条原始记录）

#### Agent 对话（AgentChatPage）

- 支持 6 类快捷提问（机构查询、高风险、排名、总体、差值占比、质控）
- 流式 SSE 显示回答
- Markdown 渲染（含表格、列表）
- 意图路由 + LLM 润色 + 模板降级三合一

#### 报告页（ReportPage）

- 医保版 / 机构版切换
- Markdown 预览
- 一键复制功能

### 8.3 状态管理

- **React Query (TanStack Query)**：管理所有服务端状态（API 数据获取、缓存、自动刷新）
- **SessionContext (React Context)**：管理全局 `session_id`，所有页面共享当前批次
- **组件本地 state**：表单输入、UI 交互状态

---

## 9. Agent 智能体设计

### 9.1 架构设计

Agent 采用**三级降级链路**确保服务高可用：

```
用户提问
    ↓
┌──────────────────────┐
│ 1. 意图路由（快路径）   │  ← 正则匹配，直接调工具函数，延迟 < 10ms
│   - 机构ID提取         │
│   - 关键词分类         │
│   - 6 类意图覆盖       │
└──────┬───────────────┘
       ↓ (命中则直接返回工具结果)
┌──────────────────────┐
│ 2. LLM 流式润色        │  ← DeepSeek 主 → Qwen 降级，SSE 流式输出
│   - DeepSeek v4-flash  │
│   - Qwen 3.6-plus 备用  │
└──────┬───────────────┘
       ↓ (LLM 不可用时)
┌──────────────────────┐
│ 3. 模板渲染（保底）     │  ← 纯 Python 模板，Markdown 表格，零依赖
└──────────────────────┘
```

### 9.2 意图路由（6 类覆盖）

| 意图 | 触发关键词 | 工具函数 | 返回内容 |
|------|-----------|---------|---------|
| 机构查询 | `ORG_xxx` / `HOSP_xxx` | `query_org_score` | 总分、排名、分项得分、风险、兑现建议 |
| 高风险清单 | 高风险 / 高危 / high risk | `list_orgs_by(risk_level="high")` | 高风险机构列表（前 10） |
| 中风险清单 | 中风险 | `list_orgs_by(risk_level="medium")` | 中风险机构列表 |
| 排名查询 | 最低 / 最差 / 末位 / 最高 / 最好 / TOP | `list_orgs_by(sort_by="final_score")` | 得分排序列表 |
| 总体概况 | 总体 / 概览 / 汇总 / dashboard | `dashboard_summary` | 机构数、平均分、风险分布 |
| 差值占比 | 差值占比 / diff ratio | 模板解释 | 口径说明 + 扣减规则表 |
| 质控异常 | 质控 / 异常 / 数据质量 / QC | `query_qc_issues` | 异常清单（前 20） |

### 9.3 工具链（4 个核心工具）

| 工具 | 功能 | 代码位置 |
|------|------|---------|
| `query_org_score` | 查询指定机构详细得分 | `agent_tools.py` |
| `list_orgs_by` | 按风险/排序列出机构 | `agent_tools.py` |
| `query_qc_issues` | 查询质控异常（可过滤） | `agent_tools.py` |
| `dashboard_summary` | 驾驶舱汇总统计 | `agent_tools.py` |

### 9.4 LLM 客户端

- **主模型**：DeepSeek v4-flash（`deepseek-chat`），OpenAI 兼容协议，SSE 流式
- **降级模型**：Qwen Turbo（`qwen-turbo`），阿里云 DashScope
- **超时**：30 秒
- **温度**：0.3（保证回答稳定）
- **System Prompt**：预设医保专业角色、口径要点、结构化输出要求

**代码位置：**
- `backend/app/services/llm_client.py` → LLM 流式调用 + provider 切换
- `backend/app/services/agent_engine.py` → 意图路由 + 模板渲染 + 流式主流程

---

## 10. 技术栈

### 10.1 后端

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | ≥3.10 | 运行环境 |
| FastAPI | ≥0.110 | Web 框架，自动 OpenAPI 文档 |
| Uvicorn | ≥0.29 | ASGI 服务器 |
| SQLAlchemy | ≥2.0 | ORM（Typed Mapped API） |
| Pandas | ≥2.2 | 数据处理与指标计算 |
| openpyxl | ≥3.1 | Excel 文件解析 |
| Pydantic | ≥2.0 | 请求/响应数据验证 |
| httpx | ≥0.27 | LLM API 异步流式调用 |
| python-dotenv | — | 环境变量管理 |

### 10.2 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| React | 19.2 | UI 框架 |
| TypeScript | 6.0 | 类型系统 |
| Vite | 8.0 | 构建工具（开发 + 生产） |
| Ant Design | 6.4 | UI 组件库 |
| @ant-design/icons | 6.2 | 图标库 |
| ECharts | 6.1 | 图表（雷达图、柱状图、饼图） |
| echarts-for-react | 3.0 | React ECharts 封装 |
| React Router | 7.18 | 前端路由 |
| @tanstack/react-query | 5.101 | 服务端状态管理 |
| Axios | 1.18 | HTTP 客户端 |
| react-markdown | 10.1 | Markdown 渲染 |
| remark-gfm | 4.0 | GFM 表格支持 |
| html2canvas | 1.4 | 截图导出 |
| jspdf | 4.2 | PDF 导出 |

### 10.3 LLM 集成

| 提供商 | 模型 | 角色 | 协议 |
|--------|------|------|------|
| DeepSeek | deepseek-chat | 主 LLM | OpenAI 兼容 |
| 通义千问 | qwen-turbo | 降级备用 | OpenAI 兼容 |
| 模板渲染 | — | 最终 fallback | 纯 Python |

---

## 11. 部署与运行

### 11.1 环境要求

- Python 3.10+
- Node.js 20+
- npm 10+

### 11.2 后端启动

```bash
cd backend
pip install -r requirements.txt
python -m app.services.rules_seed    # 初始化考核规则
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 11.3 前端启动

```bash
cd frontend
npm install
npm run dev
```

访问 `http://localhost:5173`，Vite 自动代理 `/api` 请求到后端 `8000` 端口。

### 11.4 快速重置

```bash
# 删除数据库 → 重建规则 → 灌入样本数据 → 即可从头开始
del backend\tangce_agent.db
cd backend && python -m app.services.rules_seed
curl -X POST http://localhost:8000/api/upload/sample
```

### 11.5 环境变量（`.env`）

```
# LLM 配置（可选，不配置则使用模板模式）
DEEPSEEK_API_KEY=sk-xxx
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-chat

QWEN_API_KEY=sk-xxx
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_MODEL=qwen-turbo

LLM_TIMEOUT=30
```

---

## 12. 当前状态与实测数据

### 12.1 开发状态

| 模块 | 状态 | 说明 |
|------|------|------|
| 后端 M1 数据上传 | ✅ 完成 | Excel/CSV 解析、清洗、入库 |
| 后端 M2 质控引擎 | ✅ 完成 | 5 类校验规则 |
| 后端 M3 计算引擎 | ✅ 完成 | 9 指标 Pandas 计算 + 评分排名 |
| 后端 Agent 引擎 | ✅ 完成 | 意图路由 + 模板渲染 + LLM 预留 |
| 后端 LLM 客户端 | ✅ 代码就绪 | DeepSeek/Qwen 流式调用 + fallback |
| 前端 M4 全部 6 页面 | ✅ 完成 | 驾驶舱/上传/指标/画像/Agent/报告 |
| 前后端联调 | ✅ 通过 | 5173→8000 联调验证通过 |
| LLM 实时接入 | 🔲 后补 | 代码已写好，标注为 27 号后补 |
| 扰动分析工作台 | 🔲 后补 | 指标敏感性 + TOPSIS-RSR 一致性 |
| Word/PDF 报告导出 | 🔲 后补 | 格式导出 |

### 12.2 实测数据（session_id=1）

| 指标 | 数值 |
|------|------|
| 入库记录 | 11,000 行 |
| 参评机构 | 547 家 |
| 质控异常总数 | 21,043 条 |
| 质控异常分布 | error: 56 / warning: 8,279 / info: 12,708 |
| 9 个指标计算 | 全部生效 |
| 平均得分 | 77.10 |
| 中位得分 | 80.33 |
| 得分区间 | 27 ~ 100 |
| 风险分布 | 高风险 18 / 中风险 254 / 低风险 275 |

---

## 13. 开发路线图

### 已完成（M1-M4）

| 阶段 | 内容 | 产出 |
|------|------|------|
| M1 数据管线 | 数据上传、字段映射、清洗入库 | `upload_service.py` + `upload.py` router |
| M2 质控引擎 | 5 类校验规则 | `qc_engine.py` + `qc.py` router |
| M3 计算引擎 | 9 指标 Pandas 计算 + 评分排名 | `calc_engine.py` + `rules_seed.py` + `indicators.py` router |
| M4 前端 | 6 个页面全部实现 | 驾驶舱/上传/指标/画像/Agent/报告 |

### 待完成（27 号后补）

| 阶段 | 内容 |
|------|------|
| M5 LLM 接入 | DeepSeek + Qwen 实时流式问答 |
| M6 扰动分析 | 指标敏感性分析 + 双引擎 TOPSIS-RSR 一致性 |
| M7 论文对齐 | 论文方法学对齐表 |
| M8 报告导出 | Word/PDF 格式导出 |

---

## 14. 隐私与合规

1. 参赛演示只使用脱敏数据、模拟数据或聚合数据。
2. 删除姓名、身份证、电话、详细地址、医保个人编号等直接标识符。
3. 患者 ID、机构名称统一替换为随机编号。
4. 日期保留月份或进行整体平移。
5. 对罕见病情、极端费用、极小样本机构进行合并或扰动。
6. 大模型不直接接触真实明细数据，只接收聚合结果、异常摘要和脱敏样例。

---

## 15. 后续扩展规划

1. **病种扩展**：从糖尿病扩展到高血压、慢阻肺、肾病等慢病病种。
2. **预算测算**：从考核评价扩展到预算测算和支付标准优化。
3. **过程监管**：从年度考核扩展到月度预警和过程监管。
4. **多地区适配**：从单地区方案扩展到多地区规则配置。
5. **系统对接**：从离线数据上传扩展到医保经办系统接口对接。
6. **方法学深化**：引入 TOPSIS-RSR 双引擎评分，与现行分位档评分进行一致性验证。