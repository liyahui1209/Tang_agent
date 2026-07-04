# 糖策 Agent · 数据前置处理模块设计

> **日期**：2026-07-04
> **状态**：Draft，待 review
> **作者**：Claude Code（与用户 brainstorming 沉淀）
> **范围**：糖策 Agent 的**前置数据处理模块**，跑在问答/分析/考核等主体业务之前，两件事：
> 1. 梳理 `data/processed/` 下 9 张分散附表间的业务血缘并可视化；
> 2. 按考核方案自动从分散表中提取、汇总考核所需数据集。

---

## 决策摘要

| # | 决策项 | 选定 |
|---|---|---|
| 1 | 落地形态 | **混合方案**：一期离线脚本 + 静态报告；二期加 API + 前端页面 |
| 2 | 关联关系建立 | **自动推断 + YAML 覆盖**：`data_map.generated.yaml` 保存推断结果，`data_map.yaml` 保存人工覆盖 |
| 3 | 考核规则来源 | **YAML 规则字典**：从 `考核评价方案.docx` 一次性沉淀到 `assessment_rules.yaml`，用 `data/raw/1-3整合表` 做 golden 回归 |
| 4 | MVP 指标边界 | **健康管理数据填报 100 分板块**：5 个指标（上传全面性 / 核心数据质量 / 糖化达标率 / 及时率 / 差值占比） |
| 5 | 模块位置 | `backend/app/services/data_prep/`（复用 backend 依赖，二期加 router 零改动） |
| 6 | 图谱输出形式 | 从同一份 `data_map.json` 派生 `data_map.md`（Mermaid）+ `data_map.html`（pyvis） |
| 7 | 技术细节 | pyvis + pandas + openpyxl + ruamel.yaml；pytest 单测；raw 做 golden 回归；docx 一次性人工校对沉淀 |

---

## § 1. 目标与非目标

### 目标（一期 MVP）

1. **数据地图（功能一）**：扫 `data/processed/` 下 9 张附表，产出一份包含 ER 图、字段字典、样例的**静态图谱三件套**（json / md / html），让新人 5 分钟看懂表间业务血缘。
2. **考核数据集自动提取（功能二）**：覆盖考核方案里"健康管理数据填报指标 100 分板块"的 5 个可量化指标（上传全面性、核心数据质量、糖化达标率、及时率、差值占比），产出 **5 张视图表 + 1 张对齐 raw 的整合表**，并跟 `data/raw/1-3整合表` 做 **golden 回归**。
3. 全部通过一个 CLI 入口 `python -m app.services.data_prep <sub>` 触发，产物落到 `docs/data_map/` 和 `data/assessment/`。
4. 代码位置一次到位 `backend/app/services/data_prep/`，二期只需要加 `routers/data_prep.py` 就能暴露 API，模块内部零改动。

### 非目标（一期不做）

- ❌ 满意度指标（短期签约占比，需要全市中位数逻辑）
- ❌ 附加评价项（老年患者/复杂患者/就诊纳入比例，涉及附表 7/8/9/12 独立口径）
- ❌ 交互式前端页面（数据地图页 / 提取配置页）
- ❌ 自动解析 docx（一次性人工校对沉淀到 yaml 后不再依赖）
- ❌ 数据回写 SQLite（一期只产 xlsx，二期看 Agent 侧需求再定）
- ❌ 全量数据校验框架（如 pandera / great_expectations）；一期用轻量 assert

### 成功验收标准

- 打开 `docs/data_map/data_map.html` 能看到 9 张表 + 3 条主关联（个人编码 / 医院编码 / 身份证号）+ 每张表的角色标签
- `python -m app.services.data_prep all` 一键跑通，无 error
- `verify` 子命令跑完，`regression_report.md` 里 core_quality + deviation 与 raw 整合表**逐字段一致率 ≥ 99%**（允许 1% 是脱敏样本的边界情况）

---

## § 2. 总体架构 & 数据流

### 分层模型

```
                   ┌──────────────────────────────────────┐
                   │  CLI: python -m app.services.data_prep │
                   │      {scan | map | extract | verify | all}    │
                   └────────┬─────────────────────────────┘
                            │
              ┌─────────────┴──────────────┐
              │                            │
     ┌────────▼────────┐          ┌────────▼────────┐
     │  功能一 · 数据地图  │          │  功能二 · 考核提取  │
     │                    │          │                    │
     │  scan.py           │          │  extract/           │
     │    ↓               │          │    completeness     │
     │  infer_edges.py    │          │    core_quality     │
     │    ↓               │          │    hba1c_rate       │
     │  map_builder.py    │          │    timeliness       │
     │    ↓               │          │    deviation        │
     │  renderers/        │          │                    │
     │    markdown  html  │          │  verify.py          │
     └────────┬───────────┘          └────────┬───────────┘
              │                                │
     ┌────────▼───────────┐           ┌────────▼─────────┐
     │  docs/data_map/    │           │  data/assessment/│
     │    data_map.json   │           │   *.xlsx (6 张)   │
     │    data_map.md     │           │  regression_     │
     │    data_map.html   │           │  report.md       │
     └────────────────────┘           └──────────────────┘

     共享输入：   data/processed/*.xlsx  +  config/*.yaml
     共享 golden： data/raw/1-3整合表-约1万条脱敏版.xlsx
```

### 目录布局（一次到位）

```
backend/app/services/data_prep/
  ├─ __init__.py
  ├─ config/
  │    ├─ data_map.yaml            # 表间关系人工覆盖
  │    ├─ data_map.generated.yaml  # 自动推断结果（可 diff 用）
  │    └─ assessment_rules.yaml    # 考核指标规则字典（MVP 5 项）
  ├─ scan.py         # 扫 processed 表结构、类型、样例
  ├─ infer_edges.py  # 关系推断（字段名匹配 + 值域重叠 + 唯一性）
  ├─ map_builder.py  # 合并 generated + overrides，产出 data_map.json
  ├─ renderers/
  │    ├─ markdown.py   # → docs/data_map/data_map.md（Mermaid）
  │    └─ html.py       # → docs/data_map/data_map.html（pyvis 单文件）
  ├─ extract/
  │    ├─ base.py             # IndicatorExtractor Protocol + 通用类型
  │    ├─ completeness.py     # 上传全面性 (25)
  │    ├─ core_quality.py     # 核心数据质量 (25) —— 对齐 raw
  │    ├─ hba1c_rate.py       # 糖化达标率 (25)
  │    ├─ timeliness.py       # 及时率 (25)
  │    └─ deviation.py        # 差值占比
  ├─ verify.py        # 跟 data/raw/1-3整合表 做 diff 回归
  └─ cli.py           # 总入口：python -m app.services.data_prep {sub}
```

### 数据流（两条链路彼此独立、都从 processed 出发）

**链路 A（数据地图）**：
1. `scan.py` 读 9 张 xlsx → 每张表的 `{name, columns:[{name,type,unique_rate,sample_values}], row_count}` → 内存
2. `infer_edges.py` 两两比对字段：字段名精确/近似匹配 + 值域重叠率 + 主键唯一性 → 候选边 `{from, to, on, confidence, kind}` → `data_map.generated.yaml`
3. `map_builder.py` 加载 `data_map.yaml`（人工覆盖：删边、加边、标角色/聚合关系）→ 与 generated 合并 → 权威 `data_map.json`
4. renderer 从同一份 json 派生 `.md`（Mermaid ER）和 `.html`（pyvis 单文件）

**链路 B（考核提取）**：
1. 加载 `assessment_rules.yaml`（5 项指标的口径定义 + 每项引用的 source table + join key）
2. 每个 extract 模块从 `processed/` 读需要的表 → 按规则做筛选/join/合规判定/聚合 → 各自输出一张 `data/assessment/<指标名>.xlsx`
3. `core_quality` 额外产出一张 `data/assessment/1-3整合表.xlsx`（就是 raw 那张宽表的复刻）
4. `verify.py` 拿 `data/raw/1-3整合表-约1万条脱敏版.xlsx` 与合并宽表做 diff，输出 `regression_report.md`

### 产物摆放

- 图谱：`docs/data_map/{data_map.json, data_map.md, data_map.html, regression_report.md}`（入库）
- 考核数据集：`data/assessment/*.xlsx`（`data/` 已在 `.gitignore`，不入库）

### 关键设计约束

- **两条链路不共享状态**：都从 processed 起，都读同一份 config，互不 import 内部函数——保证任一子命令可以单独跑，也保证测试隔离
- **配置驱动**：新增或修改考核指标 = 改 `assessment_rules.yaml` + 加/改一个 extract 模块（如果口径特殊），不动 CLI 也不动 map
- **产物幂等**：同样的输入跑两次，产物 bit-for-bit 一致（关键：sort by 稳定 key、不用 `datetime.now()` 打时间戳到内容里）

### CLI 入口设计

```
python -m app.services.data_prep scan      # 只扫描，打印表结构
python -m app.services.data_prep map       # 生成图谱三件套
python -m app.services.data_prep extract [--indicator=NAME]   # 全部或单个考核数据集
python -m app.services.data_prep verify    # 跟 raw 做回归
python -m app.services.data_prep all       # 一键跑 map + extract + verify
```

---

## § 3. 关系推断算法与 data_map 配置 schema

### 推断策略（三段式打分）

对 processed 下每一对表 `(T_i, T_j)` 的每一对字段 `(c_i, c_j)`，算三个分数：

| 维度 | 计算方式 | 权重 |
|---|---|---|
| **name_sim** | 规范化后（去空白、小写、拆分同义词）字符串相似度，同名 = 1.0；`个人编码` ↔ `个人编码` = 1.0；`医院编码` ↔ `医院编码` = 1.0 | 0.4 |
| **value_overlap** | 取两列各自去重值集合 A、B，算 `|A∩B| / min(|A|,|B|)`。相同 ID 域必然高重叠 | 0.4 |
| **key_role** | 一侧唯一率 ≥ 0.99 → 判定为主键侧；两侧都唯一 → 1-1；一侧唯一另一侧不唯一 → 1-N | 0.2 |

`confidence = 0.4·name_sim + 0.4·value_overlap + 0.2·key_role_match`

- `≥ 0.85` → 高置信，直接落 `data_map.generated.yaml`，图上实线
- `0.6 – 0.85` → 候选，落 yaml 但标 `status: candidate`，图上虚线
- `< 0.6` → 丢弃

### 噪声过滤（避免图上一堆冗余边）

- **维度列成对忽略**：`医院编码` + `医院名称` 是一对，只保留 `医院编码` 作为 join 边，`医院名称` 标记为 `dimension_of: 医院编码` 不画边
- **列名为空白 / `#` / ` `** 一律丢弃（附表 3 有个空白列，附表 1/2/11/12 有 `#` 序号列）
- **纯序号列**（值单调递增、无业务含义）自动打 `role: row_index`

### 语义无法自动推的部分（必须靠 YAML 覆盖）

- **聚合关系**：附表 8 = 附表 7 按 `医院编码` 聚合的结果；附表 9 = 附表 12 按 `医院编码` 的另一种统计。这类"上下游派生"关系字段名对不上、值也没有直接重叠，只能人工在 `data_map.yaml` 里声明。
- **表角色标签**：`role: 事件表 | 维度表 | 机构聚合表 | 患者维度表`，人工写进 yaml，展示时按角色着色。

### data_map.yaml 覆盖 schema

```yaml
version: 1
tables:
  附表1 入组管理:
    role: 事件表
    patient_key: 个人编码
    org_key:     医院编码
    event_type:  入组       # 用于 core_quality 合并时的"管理类型"标签
  附表2 随访管理:
    role: 事件表
    patient_key: 个人编码
    org_key:     医院编码
    event_type:  随访
  附表3 年度检查:
    role: 事件表
    patient_key: 个人编码
    org_key:     医院编码
    event_type:  年检
  附表4 签约情况统计:
    role: 患者维度表
    patient_key: 个人编码
    org_key:     医院编码
  附表7 纳入管理患者比例-个人统计:
    role: 患者维度表
    patient_key: 个人编码
    org_key:     医院编码
  附表8 纳入管理患者比例-机构统计:
    role: 机构聚合表
    org_key: 医院编码
  附表9 家签人员未签糖人头患者数统计:
    role: 机构聚合表
    org_key: 医院编码
  附表11 核心指标相关项目申报次数:
    role: 患者维度表
    patient_key: 个人编码
  附表12 签约患者门特登记情况:
    role: 患者维度表
    patient_key: 个人编码
    org_key:     医院编码

edges_override:              # 手工覆盖自动推断
  add:                       # 强制补的边（自动推没到）
    - {from: 附表7, to: 附表8, on: [医院编码], kind: aggregate}
    - {from: 附表12, to: 附表9, on: [医院编码], kind: aggregate}
  remove:                    # 强制删的边（自动误报）
    - {from: 附表1, to: 附表2, on: [医院名称]}   # 名称同源但不作 join

aggregations:
  - name: 附表8_by_医院编码
    from: 附表7 纳入管理患者比例-个人统计
    to:   附表8 纳入管理患者比例-机构统计
    group_by: [医院编码]

notes:                       # 图谱上显示的业务说明气泡
  附表1:  "入组管理，一次入组一行"
  附表2:  "随访管理，一次随访一行"
  附表3:  "年度检查，一年一行"
  附表11: "按患者维度记录 3 个核心指标的申报次数"
  附表12: "签约患者的门特登记（含性别、年龄、病种）"
```

### 产出 data_map.json 的形状（也是二期前端 API 的返回体）

```json
{
  "nodes": [
    {"id":"附表1","role":"事件表","patient_key":"个人编码","org_key":"医院编码","columns":[...],"row_count":1234},
    ...
  ],
  "edges": [
    {"from":"附表1","to":"附表11","on":["个人编码"],"kind":"1-N","confidence":0.94,"source":"inferred"},
    ...
  ],
  "aggregations": [...],
  "notes": {...}
}
```

---

## § 4. 考核规则 DSL 与 extract 模块契约

### 核心取舍

**不搞完整 DSL**。**YAML 只放"能声明的"元数据（source、口径版本、参数、golden 校对映射），公式和判定放 Python**——因为方案里有分档打分、加权公式、跨机构中位数这类逻辑，硬塞 YAML 会写成半吊子 DSL，维护成本比 Python 还高。

### assessment_rules.yaml 形状

```yaml
version: 1                              # 规则版本号，改口径先 bump 版本
consideration_period:                   # 全局考核时段
  start: "2025-04-01"
  end:   "2025-12-31"

indicators:

  completeness:                         # 上传全面性 (25 分)
    display_name: 健康管理数据上传全面性
    source_tables: [附表1, 附表2, 附表3]      # data_map.yaml 里的 key
    patient_key: 个人编码
    org_key: 医院编码
    # 每张源表里"上传标准数"和"上传量"字段名不一致，在这里做映射
    # 用数组表示"任选其一命中即可"（避免与 YAML 保留字符 | 冲突）
    field_mapping:
      uploaded:  [关键指标上传量, 关键指标上传数]         # 附表3 用"上传数"
      required:  [关键指标上传标准数]
    completeness_threshold_months: 4     # 累计签约 ≥4 个月才纳入分子
    output: data/assessment/上传全面性_机构级.xlsx

  core_quality:                         # 核心数据质量 (25 分)
    display_name: 健康管理核心数据上传质量
    source_tables: [附表1, 附表2, 附表3]
    valid_ranges:                        # 方案原文里的三个区间
      糖化血红蛋白:       [1, 25]
      肌酐:              [1, 3500]
      低密度脂蛋白胆固醇:  [0, 20]
    output: data/assessment/核心数据质量_机构级.xlsx
    golden:                              # 与 raw 对齐的映射
      file: data/raw/1-3整合表-约1万条脱敏版.xlsx
      sheet: 脱敏样本数据
      compare_columns:                    # 只对齐这些列
        - 考核指标-糖化血红蛋白是否合规
        - 考核指标-肌酐是否合规
        - 考核指标-低密度脂蛋白胆固醇是否合规

  hba1c_rate:                           # 糖化达标率 (25 分)
    display_name: 糖化血红蛋白达标率
    source_tables: [附表1, 附表2, 附表3, 附表12]  # 附表12 提供年龄和门特病种数
    thresholds:
      default: 7.0
      elderly_or_multi_disease: 7.5
      elderly_age_min: 65
    output: data/assessment/糖化达标率_机构级.xlsx

  timeliness:                           # 及时率 (25 分)
    display_name: 数据上传及时率
    source_tables: [附表1, 附表2, 附表3]
    upload_time_col:   上传时间
    business_time_col: 业务发生时间
    on_time_within_days: 31
    output: data/assessment/及时率_机构级.xlsx

  deviation:                            # 差值占比（扣减系数）
    display_name: 核心指标差值占比
    source_tables: [附表1, 附表2, 附表3, 附表11]
    join_key: 个人编码
    indicators: [糖化血红蛋白, 肌酐, 低密度脂蛋白胆固醇]
    deviation_threshold: 2               # |上传次数-申报次数| >= 2 记为有差值
    tiers: [0.20, 0.50]                  # 20% / 50% 分档
    output: data/assessment/差值占比_机构级.xlsx
    golden:
      file: data/raw/1-3整合表-约1万条脱敏版.xlsx
      sheet: 脱敏样本数据
      compare_columns:
        - 糖化血红蛋白申报次数
        - 肌酐申报次数
        - 低密度脂蛋白胆固醇申报次数
```

### 每个 extract 模块的统一契约

```python
# backend/app/services/data_prep/extract/base.py

from typing import Protocol
from dataclasses import dataclass
import pandas as pd

class IndicatorExtractor(Protocol):
    key: str                          # "completeness" / "core_quality" / ...
    display_name: str

    def extract(self,
                sources: dict[str, pd.DataFrame],   # 已按 rules 加载好的源表
                rule: dict,                         # 该指标的 yaml block
                data_map: "DataMap"                 # § 3 产出的 data_map.json
                ) -> "IndicatorResult": ...

@dataclass
class IndicatorResult:
    patient_level: pd.DataFrame | None    # 人次级明细（仅 core_quality、timeliness 输出）
    org_level: pd.DataFrame                # 机构级汇总（必出，含机构、分子、分母、比率）
    meta: dict                             # 参数、规则版本、行数、生成时间
```

- 每个 extractor 一个文件，一个类，只做一件事
- **不共享中间状态**——每个都从 processed 重新加载自己需要的表
- `patient_level` DataFrame 的 schema 由 extractor 自己声明（用于 core_quality 合并成 raw-like 宽表时能识别列）
- `org_level` DataFrame 强制 schema：`{医院编码, 医院名称, 分子, 分母, 比率, ...额外列}` —— 这样二期打分模块能通用地消费

### 特殊模块：core_quality 合并宽表

`core_quality.extract()` 除了产 `org_level` 外，还负责产 `data/assessment/1-3整合表.xlsx`：

- 附表 1/2/3 各自打上 `管理类型 = 入组/随访/年检` 标签，纵向拼
- 按 `个人编码` left join 附表 11 拿 3 个申报次数列
- 按 `个人编码` left join 附表 12 拿性别、身份证号、组合编码
- **列顺序、列名严格对齐 raw**——`verify.py` 才能做 pandas assert_frame_equal

### verify.py 做什么

- 加载 `data/raw/1-3整合表-约1万条脱敏版.xlsx`
- 按 rule 里的 `compare_columns` 逐列 diff
- 数值列容差 `1e-6`，字符串列精确匹配
- 输出 `docs/data_map/regression_report.md`：
  - 每列一致率
  - 差异样本前 20 行（`样本序号`, `字段`, `expected`, `actual`, `diff_type`）
  - 一致率 < 99% 时 CLI exit code 非 0（CI 友好）

---

## § 5. 分阶段交付计划

拆成 4 个可独立验收的 Phase，每 Phase 结束都有明确产物可看。

### Phase 0 · 脚手架 + 规则沉淀（0.5 天）

**做**：

- 建 `backend/app/services/data_prep/` 目录骨架（空的 py 文件占位）
- 加依赖：`pyvis`、`ruamel.yaml` 到 `backend/requirements.txt`
- 起 `docs/data_map/` 空目录；`data/assessment/` 由 CLI 首次运行时自动创建（`data/` 整目录已在 `.gitignore`，无需额外配置）
- **一次性人工工作**：AI 辅助读 `docs/考核评价方案.docx` → 产出 `assessment_rules.yaml` 草稿 → 人工按 §4 schema 校对定稿
- 初始 `data_map.yaml` 写出每张表的 `role / patient_key / org_key / event_type`（9 张，10 分钟）

**完成标志**：CLI 骨架 `python -m app.services.data_prep --help` 打得开，能列出所有子命令；两个 yaml 都过 schema 校验

### Phase 1 · 功能一 · 数据地图（1–1.5 天）

**做**：`scan.py` → `infer_edges.py` → `map_builder.py` → `renderers/{markdown,html}.py`

**里程碑**：

1. `python -m app.services.data_prep scan` → 打印每张表的字段/类型/唯一率
2. `python -m app.services.data_prep map` → 生成 `data_map.generated.yaml`（可 diff 检查推断质量）+ `data_map.json`
3. renderer 出 `data_map.md`（Mermaid ER）和 `data_map.html`（pyvis）
4. 打开 html：9 节点 + 至少 3 条主关联（个人编码 / 医院编码 / 身份证号）+ 每节点角色着色 + 悬停看字段样例

**完成标志**：把 `data_map.html` 发给"没看过这些表的人"，10 分钟能说出"哪几张是同一患者的事件表"

### Phase 2 · 功能二 · 5 个考核指标 extract（2–3 天）

**顺序**（按依赖和复杂度）：

1. `completeness`（最简单，字段现成 `关键指标上传率`）
2. `timeliness`（简单，`上传时间 - 业务发生时间`）
3. `core_quality` + 合并宽表（**最重要**，直接对齐 raw 做 golden 回归）
4. `deviation`（依赖 core_quality 的合并宽表 + 附表 11）
5. `hba1c_rate`（最复杂，年龄+多病联合判定，需要 join 附表 12）

**每个 extract 完成标志**：

- 单测通过（fixture 小表 + 已知输出）
- `python -m app.services.data_prep extract --indicator=<xxx>` 能跑出 `data/assessment/<xxx>.xlsx`
- `org_level` DataFrame 严格 schema：`{医院编码, 医院名称, 分子, 分母, 比率}`

**Phase 2 收尾标志**：

- `python -m app.services.data_prep verify` 跑通，`regression_report.md` 显示 core_quality + deviation 与 raw 一致率 ≥ 99%
- `data/assessment/` 下 6 张 xlsx 齐（5 个指标 + 1 张对齐 raw 的整合表）

### Phase 3 · CLI 打通 + 文档（0.5 天）

**做**：

- `python -m app.services.data_prep all` 一键跑完两条链路
- `docs/data_prep_README.md`：怎么运行、每份产物看什么、怎么改配置
- 把 §3 §4 里的 yaml schema 抄进 `data_map.yaml` 和 `assessment_rules.yaml` 顶部注释

**完成标志**：新人 clone repo → 读 README → 一次 `all` 命令跑完，能看懂所有产物

### 总工作量

Phase 0–3 共 **4–5 个工作日**，可以完全在这个 spec 里交付。

---

## 二期路线图（不在本 spec 范围）

- **Phase 4**：加 `backend/app/routers/data_prep.py`：
  - `GET /api/data-map`（返回 data_map.json）
  - `POST /api/data-extract/{indicator}`（触发 extract，返回 xlsx URL）
  - `GET /api/regression-report`
- **Phase 5**：前端"数据地图"页面：G6 / ECharts Graph 消费 data_map.json；"考核数据集"页面消费 extract API
- **未来**：
  - 补 satisfaction 板块（短期签约占比，需要跨机构中位数）
  - 补 additional 板块（老年/复杂/就诊纳入 3 个附加项）
  - 补打分模块（按 §4 里 tiers / percentiles 分档给分）

---

## 附录 A · 9 张附表速查

| 表名 | 角色 | 患者主键 | 机构主键 | 关键业务 |
|---|---|---|---|---|
| 附表1 入组管理 | 事件表 | 个人编码 | 医院编码 | 一次入组一行，含考核 3 指标 + 关键指标数十项 |
| 附表2 随访管理 | 事件表 | 个人编码 | 医院编码 | 一次随访一行，字段与附表 1 高度相似 |
| 附表3 年度检查 | 事件表 | 个人编码 | 医院编码 | 一年一行，字段最多（含眼底、足筛查等） |
| 附表4 签约情况统计 | 患者维度表 | 个人编码 | 医院编码 | 签约起止时间、累计签约月数（**一期用于 completeness 的 ≥4 月阈值**）；"是否短期签约"字段二期满意度指标才用 |
| 附表7 纳入管理患者比例-个人统计 | 患者维度表 | 个人编码 | 医院编码 | 就医次数、签约标记（二期附加项用） |
| 附表8 纳入管理患者比例-机构统计 | 机构聚合表 | — | 医院编码 | 是附表 7 的机构级聚合结果（二期用） |
| 附表9 家签人员未签糖人头患者数统计 | 机构聚合表 | — | 医院编码 | 机构级人次/人数统计（二期用） |
| 附表11 核心指标相关项目申报次数 | 患者维度表 | 个人编码 / 身份证号 | — | 3 个核心指标的医保申报次数（**一期用于差值占比**） |
| 附表12 签约患者门特登记情况 | 患者维度表 | 个人编码 / 身份证号 | 医院编码 | 性别、出生日期、门特病种（**一期用于糖化达标率的年龄+多病判定** 和 core_quality 合并宽表） |

## 附录 B · MVP 5 个指标与源表的映射

| 指标 | 分值 | 主源表 | 辅助源表 | 输出 |
|---|---|---|---|---|
| 上传全面性 | 25 | 附表 1/2/3 | 附表 4（累计签约月数） | 上传全面性_机构级.xlsx |
| 核心数据质量 | 25 | 附表 1/2/3 | — | 核心数据质量_机构级.xlsx + 1-3整合表.xlsx |
| 糖化达标率 | 25 | 附表 1/2/3 | 附表 12（年龄+多病） | 糖化达标率_机构级.xlsx |
| 及时率 | 25 | 附表 1/2/3 | — | 及时率_机构级.xlsx |
| 差值占比 | 扣减系数 | 附表 1/2/3 + 附表 11 | — | 差值占比_机构级.xlsx |
