# 数据预处理模块审美优化计划

## 背景与问题

用户反馈「数据预处理」页面排版审美不佳。经排查，核心问题有两个：

1. **项目未配置 Tailwind CSS**：`PreprocessingPage.tsx`、`ExtractionPanel.tsx`、`TableDetailDrawer.tsx` 中使用了大量 Tailwind 类名（如 `p-6`、`flex`、`gap-4`、`text-gray-600`、`bg-gray-50`、`space-y-4` 等），这些类名在 `index.css` 中均未定义，实际渲染时无效，导致间距、颜色、布局不可控。
2. **未遵循全局设计系统**：其他模块（考核驾驶舱、指标测算、数据导入、考核报告、机构画像）统一使用 `src/index.css` 中定义的 `.page`、`.page-header`、`.ph-icon`、`.ph-sub`、`.app-card`、`.stat-card` 等类，而预处理模块仍使用 Ant Design 默认样式和无效 Tailwind 类，视觉上显得割裂。

## 设计目标

- 删除所有无效 Tailwind 类名，改用项目全局 CSS 类或 Ant Design `style` 属性。
- 统一页面外层、页头、卡片、统计卡样式，使其与驾驶舱、指标测算等模块风格一致。
- 优化信息层级：顶部统计概览 → 内容区 Tab/Card → 抽屉详情。
- 保持现有功能和交互不变。

## 关键设计系统参考

参考文件：`frontend/src/index.css`

| 类/变量 | 作用 |
|---|---|
| `.page` | 页面纵向内边距 `padding: 4px 0 24px` |
| `.page-header` | 页头 flex 布局，`gap: 14px`，`margin-bottom: 22px` |
| `.ph-icon` | 44×44px 青蓝色圆角图标容器 |
| `.page-header h1` | 22px / 600 字重标题 |
| `.ph-sub` | 13px 灰色副标题 |
| `.app-card` | 白底 + 细边框 + 14px 圆角 + 轻阴影 |
| `.stat-card` | 统计卡，圆角 14px，标题 `--text-3` |
| `--brand`, `--surface`, `--border`, `--text`, `--text-2`, `--text-3`, `--r-lg`, `--shadow-sm` 等 | 全局颜色/圆角/阴影变量 |

## 修改文件

### 1. `frontend/src/pages/PreprocessingPage.tsx`

**改动点：**

1. 外层容器由 `<div className="p-6">` 改为 `<div className="page">`。
2. 页头改为标准结构：
   ```tsx
   <div className="page-header">
     <div className="ph-icon"><DatabaseOutlined /></div>
     <div>
       <h1>数据预处理</h1>
       <div className="ph-sub">自动梳理 data/processed 中的分散表关系，并抽取生成考核可用的宽表数据</div>
     </div>
   </div>
   ```
3. 删除所有 Tailwind 类名（`mb-6`、`mr-1`、`text-base font-medium`、`flex items-center gap-4`、`text-sm whitespace-nowrap`、`space-y-4`、`list-disc pl-4 space-y-1 text-sm mt-1` 等），改为内联 `style` 或移除。
4. 新增顶部统计卡行（`Row gutter={16}` + `Col` + `Card className="stat-card"` + `Statistic`）：
   - 数据表数量：`tables.length`
   - 表关系数量：`relationships.length`
   - 抽取任务数：`jobs?.length`（复用 `useExtractions()`）
   - 最近任务状态：`jobs` 中 `created_at` 最新一条的 `status`
5. `Tabs` 标签图标使用 `style={{ marginRight: 4 }}` 替代 `className="mr-1"`。
6. ER 图 `Card` 保持 `className="app-card"`，extra 区域用内联 flex 样式对齐。

**新增依赖：** 在 `PreprocessingPage.tsx` 中引入 `useExtractions`、引入 `Row`、`Col`、`Statistic`（已有 `Card` 等）。

### 2. `frontend/src/components/preprocessing/ExtractionPanel.tsx`

**改动点：**

1. 将单卡片拆为三层 `app-card`：
   - **控制区**：「考核数据抽取」说明、输出方式、会话/文件名、执行按钮、loading/error 提示。
   - **结果摘要**（条件渲染）：用 `Descriptions` 展示输出方式、生成行数、完成时间，并提供下载/驾驶舱按钮。
   - **抽取历史**：展示历史任务表格。
2. 删除所有 Tailwind 类名（`space-y-6`、`mb-4 text-gray-600`、`w-full`、`ml-4`、`max-w-md`、`mt-1`、`py-8 text-center`、`mt-2` 等），改为内联 `style`。
3. 说明文字颜色改为 `var(--text-2)`，结果消息列表改为内联样式 `<ul>`。
4. `Table` 去掉 `bordered`，与其他页面表格风格一致。
5. `Alert` 嵌套结构简化，避免过度嵌套 `Space`。

### 3. `frontend/src/components/preprocessing/TableDetailDrawer.tsx`

**改动点：**

1. 删除所有 Tailwind 类名（`mb-6`、`p-4 bg-gray-50 rounded-lg`、`mt-1 text-gray-700`、`mb-2 font-medium`、`space-y-2`、`p-3 bg-gray-50 rounded-lg`、`flex items-center gap-2`、`mt-1 text-gray-600 text-sm`、`mr-2`、`text-gray-500` 等），改为内联 `style` 或全局变量。
2. `Descriptions` 去掉 `bordered`，改为 `bordered={false}`，底部间距用 `style={{ marginBottom: 24 }}`。
3. 业务说明块改为 `Card className="app-card" size="small"`。
4. 「字段列表」用 `Card className="app-card" size="small" title="字段列表"` 包裹，`Table` 去掉 `bordered`。
5. 「关联关系」区块用 `div` + CSS 变量背景（`--surface-2`）和圆角（`--r-md`）替代 `bg-gray-50 rounded-lg`。
6. 样例值颜色改为 `var(--text-3)`。

### 4. `frontend/src/components/preprocessing/DataGraph.tsx`（可选）

**改动点：**

- 保持主逻辑不变。
- tooltip HTML 中硬编码色 `#666` 可改为 `var(--text-3)`，提升与设计系统一致性。

## 数据统计来源

| 统计项 | 数据来源 |
|---|---|
| 数据表数量 | `usePreprocessingSchema()` → `data.tables.length` |
| 表关系数量 | `usePreprocessingSchema()` → `data.relationships.length` |
| 抽取任务数 | `useExtractions()` → `jobs.length` |
| 最近任务状态 | `useExtractions()` → 取 `created_at` 最新的 `job.status` |

`ExtractionPanel` 与 `PreprocessingPage` 同时调用 `useExtractions()` 不会产生额外请求，React Query 会自动去重缓存。

## 改动顺序

1. `PreprocessingPage.tsx`（先稳定外层容器、页头、统计卡）。
2. `ExtractionPanel.tsx`（拆分三层卡片、替换 Tailwind 类）。
3. `TableDetailDrawer.tsx`（替换 Tailwind 类、卡片化信息块）。
4. `DataGraph.tsx`（仅可选微调 tooltip 颜色）。

## 验证方式

1. 启动开发服务器：
   ```powershell
   cd "e:\coding-1\糖策agent\frontend"
   npm run dev
   ```
2. 访问左侧菜单「数据预处理」。
3. 检查清单：
   - [ ] 页面外层为 `.page`，无 `p-6` 残留。
   - [ ] 页头为标准 `.page-header` + `.ph-icon` + `h1` + `.ph-sub`。
   - [ ] 页头下方有 4 张 `.stat-card` 统计卡。
   - [ ] 「数据关系图谱」与「考核数据抽取」Tab 可正常切换。
   - [ ] ER 图卡片带 `.app-card` 圆角阴影。
   - [ ] 抽取 Tab 控制区/结果摘要/抽取历史为三个独立 `app-card`。
   - [ ] 抽取历史表格无外侧边框。
   - [ ] 点击 ER 图节点打开 Drawer，业务说明块和字段列表为卡片化样式，无边框 Descriptions/Table。
   - [ ] DevTools 中不存在 `text-gray-*`、`bg-gray-50`、`p-6`、`flex`、`gap-4` 等无效 Tailwind 类名。
4. 构建检查：
   ```powershell
   npm run build
   ```

## 潜在风险

1. **Tailwind 类移除后间距变化**：原 `p-6` 为 24px，改为 `.page` 后 `padding: 4px 0 24px`，与 `AppLayout.Content` 的 24px 内边距组合后，整体留白与其他页面一致。
2. **`useExtractions` 双订阅**：React Query 会自动去重，无需额外处理。
3. **Ant Design v6 API 兼容性**：如 `Drawer.bodyStyle` 有 deprecation 提示，可同步迁移到 `styles={{ body: ... }}`。
4. **功能回归**：修改仅涉及样式，不涉及 API 调用和状态逻辑，但需在执行抽取、下载、跳转驾驶舱、Drawer 开关等交互上回归验证。
