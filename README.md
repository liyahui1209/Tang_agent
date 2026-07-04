# 糖策 Agent

> 天津市糖尿病门特按人头总额付费考核结算智能体。将传统 Excel 人工核查转化为标准化、可计算、可解释的智能体工作流。

详细方案见 [`docs/糖策Agent项目方案.md`](docs/糖策Agent项目方案.md)。

---

## 目录结构

```
糖策agent/
├── backend/         # FastAPI + Pandas + SQLAlchemy 后端
│   ├── app/         # 主应用（routers / services / models）
│   ├── sample_data/ # 内置样本数据
│   ├── uploads/     # 用户上传文件（本地，不入库）
│   └── tangce_agent.db  # SQLite 数据库
├── frontend/        # React 19 + TS + Ant Design 6 + ECharts
│   └── src/
│       ├── pages/       # 6 个页面：Dashboard / Upload / Indicator / OrgProfile / AgentChat / Report
│       ├── components/  # 按功能分组的组件
│       ├── api/         # 后端 API 封装
│       └── hooks/       # 自定义 hook
├── docs/            # 项目文档
│   ├── 糖策Agent项目方案.md    # 主方案
│   ├── 开发进度.md
│   ├── 论文参考.md
│   └── 项目沟通纪要.md
├── data/            # 本地数据（不入库）
│   ├── raw/         # 原始分散附表 xlsx
│   └── processed/   # 整合后数据
├── poster/          # 展示海报及生成脚本（不入库）
│   ├── generate_poster.py
│   ├── export_tangce_poster.js
│   └── tangce_agent_poster.{html,png,pdf}
└── scripts/         # 一次性调试脚本
    ├── demo_api.py
    └── build_preview.py
```

---

## 快速启动

**后端：**
```bash
cd backend
pip install -r requirements.txt
python -m app.services.rules_seed
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**前端：**
```bash
cd frontend
npm install
npm run dev   # http://localhost:5173，Vite 代理 /api → :8000
```

**快速重置：**
```bash
rm backend/tangce_agent.db
cd backend && python -m app.services.rules_seed
curl -X POST http://localhost:8000/api/upload/sample
```

---

## 技术栈

- **后端**：Python 3.10+ / FastAPI / Pandas / SQLAlchemy / SQLite（可切 PostgreSQL）
- **前端**：React 19 / TypeScript / Vite / Ant Design 6 / ECharts 6 / TanStack Query
- **LLM**：DeepSeek 主 + Qwen 降级 + 模板保底（三级降级）

---

## 更多

完整架构、数据模型、指标口径、Agent 设计、API 清单等，见 [`docs/糖策Agent项目方案.md`](docs/糖策Agent项目方案.md)。
