# 数据预处理模块实现计划

## Context

当前 `data/processed` 目录下存放了 9 个分散的 Excel 附表，表与表之间通过 `医院编码`、`个人编码`、`组合编码` 等业务字段关联，但这些关系对新人或不熟悉数据的人并不直观。同时，后续“业务逻辑考核”需要从多张分散表中按规则提取、汇总出考核所需数据，手动处理效率低且容易出错。

本模块作为 Agent 前置数据处理环节，在主体业务（问答、分析、考核）运行之前完成两项工作：
1. 自动梳理并可视化 `processed` 中各表之间的业务关联（数据逻辑图谱）。
2. 根据考核规则从分散表中自动抽取、关联、汇总，生成与 `data/raw` 对齐的考核宽表，支持下载文件或直接创建 UploadSession 进入现有指标测算流程。

## Recommended Approach

### 1. 前端路由与菜单

- **路由**：`/preprocessing`
- **菜单项**：`数据预处理`，图标使用 `DatabaseOutlined` 或 `ApartmentOutlined`
- **菜单位置**：侧边栏中放在「数据导入」之前，顺序为：考核驾驶舱 → 数据预处理 → 数据导入 → 指标测算 → Agent 对话 → 考核报告
- **页面**：`frontend/src/pages/PreprocessingPage.tsx`，内部用 Tabs 区分「数据关系图谱」和「考核数据抽取」
- **子组件**：
  - `frontend/src/components/preprocessing/DataGraph.tsx`：ER 图谱
  - `frontend/src/components/preprocessing/TableDetailDrawer.tsx`：节点/边详情抽屉
  - `frontend/src/components/preprocessing/ExtractionPanel.tsx`：抽取规则、执行、结果预览、下载/创建 Session

### 2. 后端架构

新增 `backend/app/routers/preprocessing.py` 并注册到 `backend/app/main.py`。

#### 2.1 新增模型（`backend/app/models/preprocessing.py`）

使用 SQLAlchemy 2.0 `Mapped` / `mapped_column` 风格，与现有模型一致：

- `ProcessedTableMetadata`：缓存解析出的表/Sheet 元数据、字段列表、样本、业务说明。
- `ProcessedRelationship`：缓存推断出的表间关系、关联字段、基数、置信度、业务说明。
- `ExtractionJob`：记录每次抽取任务的状态、输出模式、产物路径、生成的 `upload_session_id`、行数等。

#### 2.2 新增服务层

- `backend/app/services/schema_discovery_service.py`
  - 扫描 `data/processed` 下所有 `.xlsx`。
  - 读取每个文件的 Sheet 列表，过滤空/隐藏 Sheet。
  - 对每 Sheet 读取前 200 行，推断字段类型，收集样本数据。
  - 生成 `table_key`（如 `附表1_入组管理`）。
- `backend/app/services/relationship_inference_service.py`
  - 基于候选键清单推断关系：`医院编码`、`个人编码`、`组合编码`/`组合条件`、`身份证号`、`门特登记病种编码`。
  - 对公共字段计算唯一值比例，推断基数：`1:1`、`1:N`、`N:M`。
  - `组合条件` 归一化为 `组合编码`，避免重复边。
  - 输出置信度和业务说明。
- `backend/app/services/assessment_extraction_service.py`
  - 以 `附表4 患者签约明细` 为基础粒度（`医院编码 + 个人编码`）。
  - 按规则左连接其它 processed 表并聚合。
  - 生成与 `RawRecord` / `EXCEL_COLUMN_MAP` 对齐的宽表。
  - 支持两种输出：
    - `output_mode=file`：写入 `backend/uploads/extracted_{job_id}.xlsx`
    - `output_mode=session`：调用 `upload_service.create_session()` + `ingest_dataframe()` 创建新 UploadSession
- `backend/app/services/preprocessing_config.py`
  - 字段别名映射（如 `组合条件` → `组合编码`）。
  - 表级/字段级业务说明手写字典（可维护、可审计）。
  - 抽取规则声明式配置 `EXTRACTION_RULES`。
  - 预留 LLM 增强入口，对缺少说明的字段异步生成描述。

#### 2.3 API 端点

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/preprocessing/schema` | 返回缓存的表元数据与关系图 |
| POST | `/api/preprocessing/schema/refresh` | 重新扫描 `data/processed` 并更新元数据 |
| GET | `/api/preprocessing/tables/{table_key}` | 返回单表详情 |
| POST | `/api/preprocessing/extract` | 执行考核数据抽取 |
| GET | `/api/preprocessing/extractions` | 列出抽取任务历史 |
| GET | `/api/preprocessing/extractions/{job_id}` | 任务详情 |
| GET | `/api/preprocessing/extractions/{job_id}/download` | 下载生成的 Excel/CSV |

### 3. 数据关系可视化

- **可视化库**：使用现有 `echarts` + `echarts-for-react` 的 `graph` 系列，零新增依赖。
- **节点**：表/Sheet，大小映射 `sqrt(row_count)`，按业务主题分组着色。
- **边**：线宽映射置信度，标签显示关联字段与基数（`1:1`/`1:N`/`N:M`），不同基数用不同线型。
- **交互**：
  - 点击节点：抽屉展示字段列表、类型、样本、业务说明。
  - 点击边：展示两端关联字段、基数、业务说明。
  - 支持缩放、拖拽、图例筛选。

### 4. 考核数据抽取

- **目标粒度**：`医院编码 + 个人编码`，与 `data/raw` 一致。
- **基础表**：`附表4 患者签约明细`（覆盖 11,019 名签约患者）。
- **Join 策略**：其余表按 `医院编码 + 个人编码` 左连接；`身份证号` 仅在 `个人编码` 缺失时作为 fallback，需注意脱敏 ID 重复问题。
- **聚合规则**（按目标字段配置）：
  - 计数/上传量/申报次数：求和
  - 指标值：取最大/最新
  - 日期：开始取最小，结束/上传取最大
  - 布尔合规：任一合规即为合规
  - 年龄：由出生日期推导至 2026-12-31
- **输出格式**：
  - 文件：列名与 `data/raw` 中文列名一致，便于人工核对。
  - Session：列名走 `EXCEL_COLUMN_MAP` 映射为英文字段，复用 `upload_service.ingest_dataframe()` 入库。

### 5. 业务说明：手写配置 + LLM 自动补全

- **默认来源**：`preprocessing_config.py` 中维护表级/字段级说明字典。
- **LLM 增强**：当某表/字段无手写说明时，调用后端 LLM 客户端（复用 `backend/app/services/llm_client.py`）生成描述，结果回写到 `ProcessedTableMetadata` / `ProcessedRelationship` 的 `business_desc` 字段。
- **触发方式**：在「数据关系图谱」Tab 提供「智能补充说明」按钮，异步调用，避免首次加载依赖 LLM。

### 6. 关键可复用代码

- `backend/app/services/upload_service.py`
  - `read_excel_to_df()`：读取 processed 文件
  - `_parse_date()`、`_parse_bool()`、`_safe_int()`、`_safe_float()`、`_safe_str()`：类型转换
  - `create_session()`、`ingest_dataframe()`：将抽取结果接入现有 raw_records 流程
- `backend/app/models/input_tables.py`：`RawRecord` 模型与字段定义
- `backend/app/services/llm_client.py`：LLM 调用（说明增强）
- 前端：`AppLayout` / `SideMenu` 布局、`ReactECharts`、`useQuery/useMutation` 模式、`api/index.ts` 的 axios 实例

### 7. 实施顺序

1. **后端元数据与 Schema 发现**
   - 新增 `preprocessing.py` 模型
   - 实现 `schema_discovery_service.py` 与 `relationship_inference_service.py`
   - 实现 `preprocessing_config.py` 的别名与说明配置
   - 新增 `preprocessing.py` router，注册到 `main.py`
   - 验证 `/schema` 与 `/schema/refresh` 返回正确

2. **前端数据关系图谱页面**
   - 扩展 `types/index.ts`、`api/index.ts`、`hooks/useApi.ts`
   - 新增 `DataGraph.tsx`、`TableDetailDrawer.tsx`
   - 新增 `PreprocessingPage.tsx`，注册路由与菜单
   - 验证图谱渲染、节点/边交互

3. **考核数据抽取**
   - 完善 `EXTRACTION_RULES`
   - 实现 `assessment_extraction_service.py`
   - 增加 `/extract`、`/extractions`、`/download` 端点
   - 新增前端 `ExtractionPanel.tsx`
   - 验证 file 与 session 两种输出模式

4. **集成与打磨**
   - 添加 loading、错误提示、空状态
   - 抽取完成后提供「跳转到驾驶舱」与「下载文件」双动作
   - 处理边界情况：空目录、Sheet 解析失败、缺少关键 join 字段等
   - 接入 LLM 说明增强（可选按钮）

### 8. 验证计划

#### 8.1 数据关系图谱
- 调用 `POST /api/preprocessing/schema/refresh`，确认返回 tables 数量 >= 9。
- 确认 `附表1_入组管理` 与 `附表2_随访管理` 之间存在 join 字段为 `[医院编码, 个人编码]` 的边。
- 打开 `/preprocessing`，默认显示关系图谱；点击节点/边，抽屉展示正确元数据。

#### 8.2 考核数据抽取
- 调用 `POST /api/preprocessing/extract`，`output_mode=file` 成功生成可下载 Excel，列数 >= 25。
- 调用 `POST /api/preprocessing/extract`，`output_mode=session` 成功生成新 `UploadSession`，`raw_records` 出现新记录。
- 对新 session 调用 `/api/indicators/calculate/{session_id}` 可正常跑通。
- 前端「考核数据抽取」Tab 可预览前 20 行、可下载文件、可创建 Session 并跳转 `/dashboard`。

#### 8.3 回归验证
- 前端 `npm run build` 无 TypeScript 错误。
- 后端启动无异常。
- 原有 `/upload`、`/indicators`、`/dashboard` 流程不受影响。
- 侧边栏菜单跳转正常，`/` 首页仍为项目展示页。

## Critical Files

- `backend/app/models/preprocessing.py`
- `backend/app/services/schema_discovery_service.py`
- `backend/app/services/relationship_inference_service.py`
- `backend/app/services/assessment_extraction_service.py`
- `backend/app/services/preprocessing_config.py`
- `backend/app/routers/preprocessing.py`
- `backend/app/main.py`
- `frontend/src/pages/PreprocessingPage.tsx`
- `frontend/src/components/preprocessing/DataGraph.tsx`
- `frontend/src/components/preprocessing/ExtractionPanel.tsx`
- `frontend/src/components/preprocessing/TableDetailDrawer.tsx`
- `frontend/src/components/layout/SideMenu.tsx`
- `frontend/src/App.tsx`
- `frontend/src/types/index.ts`
- `frontend/src/api/index.ts`
- `frontend/src/hooks/useApi.ts`
