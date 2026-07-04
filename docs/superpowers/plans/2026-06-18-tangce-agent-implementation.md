# 糖策 Agent 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建糖尿病门特按人头总额付费考核与结算智能体的全栈 MVP（6 页面 + 5 后端服务模块），支持演示视频录制。

**Architecture:** 前后端分离，FastAPI 提供 REST API，React + Ant Design 渲染 UI，Pandas 处理指标计算，SQLite 存储数据。Agent 对话采用规则驱动的查询+模板填充（预生成模式），不实时调用大模型。

**Tech Stack:** React 18 + TypeScript + Ant Design 5 + ECharts, FastAPI + Pandas + SQLAlchemy + SQLite, Vite

## Global Constraints

- 截止日期：2026-06-27（9 天开发周期）
- 数据库：SQLite 开发，PostgreSQL 生产（通过 SQLAlchemy 切换）
- Agent：预生成模式，不实时调用大模型 API
- 脱敏数据：不上传真实敏感个人数据
- Python ≥ 3.10，Node ≥ 18
- 所有指标计算走 Python 确定性逻辑，不走大模型
- 前端 React 18 + TypeScript，后端 Python FastAPI

## File Structure

```
tangce-agent/
├── frontend/                    # React 前端
│   ├── src/
│   │   ├── pages/               # 6 个页面组件
│   │   ├── components/          # 按功能域分组的可复用组件
│   │   ├── api/index.ts         # Axios 封装 + API 函数
│   │   ├── hooks/useApi.ts      # React Query hooks
│   │   ├── types/index.ts       # TypeScript 类型定义
│   │   ├── App.tsx              # 路由定义
│   │   └── main.tsx             # 入口
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
│
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口 + CORS
│   │   ├── config.py            # 数据库 URL 等配置
│   │   ├── database.py          # SQLAlchemy 引擎 + Session
│   │   ├── models/              # ORM 模型（输入表 + 系统表）
│   │   ├── schemas/             # Pydantic 请求/响应模型
│   │   ├── routers/             # API 路由（按功能域）
│   │   ├── services/            # 核心业务逻辑
│   │   └── utils/validators.py  # 校验工具函数
│   ├── sample_data/             # 6 个 CSV + 1 个规则表
│   ├── requirements.txt
│   └── pyproject.toml
│
└── docs/superpowers/
    ├── specs/2026-06-18-tangce-agent-design.md
    └── plans/2026-06-18-tangce-agent-implementation.md
```

---

## Phase 1: 基础搭建（Day 1-2）

### Task 1: 初始化后端项目骨架

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/config.py`
- Create: `backend/app/database.py`

**Interfaces:**
- Produces: FastAPI app instance (`app.main:app`), `get_db()` session generator, `Config` class with `DATABASE_URL`

- [ ] **Step 1: Create pyproject.toml**

```toml
[project]
name = "tangce-agent"
version = "0.1.0"
description = "糖策 Agent - 糖尿病门特考核结算智能体"
requires-python = ">=3.10"
dependencies = [
    "fastapi>=0.110.0",
    "uvicorn[standard]>=0.29.0",
    "sqlalchemy>=2.0.0",
    "pandas>=2.2.0",
    "openpyxl>=3.1.0",
    "python-multipart>=0.0.9",
    "pydantic>=2.0.0",
]
```

- [ ] **Step 2: Create requirements.txt**

```
fastapi>=0.110.0
uvicorn[standard]>=0.29.0
sqlalchemy>=2.0.0
pandas>=2.2.0
openpyxl>=3.1.0
python-multipart>=0.0.9
pydantic>=2.0.0
```

- [ ] **Step 3: Create app/config.py**

```python
import os

class Config:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./tangce_agent.db"
    )
    # PostgreSQL 切换：export DATABASE_URL=postgresql://user:pass@localhost/tangce
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

config = Config()
```

- [ ] **Step 4: Create app/database.py**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import config

engine = create_engine(
    config.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in config.DATABASE_URL else {},
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    Base.metadata.create_all(bind=engine)
```

- [ ] **Step 5: Create app/main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import config
from app.database import init_db

app = FastAPI(
    title="糖策 Agent API",
    description="糖尿病门特按人头总额付费考核与结算智能体",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/api/health")
def health_check():
    return {"status": "ok"}
```

- [ ] **Step 6: Install dependencies and verify startup**

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Verify: `curl http://localhost:8000/api/health` returns `{"status": "ok"}`

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat: scaffold backend project with FastAPI + SQLAlchemy"
```

---

### Task 2: 创建数据库 ORM 模型

**Files:**
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/input_tables.py`
- Create: `backend/app/models/system_tables.py`

**Interfaces:**
- Consumes: `app.database.Base`
- Produces: 6 input table models + 6 system table models (see spec §4)

- [ ] **Step 1: Create app/models/__init__.py**

```python
from app.models.input_tables import (
    PatientProfile, ContractRecord, HealthUploadRecord,
    LabResult, ClaimItem, AssessmentRule,
)
from app.models.system_tables import (
    UploadSession, FieldMapping, QCResult,
    IndicatorResult, OrgAssessmentResult,
)
```

- [ ] **Step 2: Create app/models/input_tables.py**

```python
from datetime import date
from sqlalchemy import String, Integer, Float, Boolean, Date, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class PatientProfile(Base):
    __tablename__ = "patient_profile"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    patient_id: Mapped[str] = mapped_column(String(50), nullable=False)
    age: Mapped[int | None] = mapped_column(Integer)
    gender: Mapped[str | None] = mapped_column(String(10))
    insured_type: Mapped[str | None] = mapped_column(String(50))
    org_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    is_elderly: Mapped[bool] = mapped_column(Boolean, default=False)
    complex_disease_count: Mapped[int] = mapped_column(Integer, default=0)
    is_diabetes_outpatient: Mapped[bool] = mapped_column(Boolean, default=False)

class ContractRecord(Base):
    __tablename__ = "contract_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    patient_id: Mapped[str] = mapped_column(String(50), nullable=False)
    org_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    contract_start_date: Mapped[date | None] = mapped_column(Date)
    contract_end_date: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    service_months: Mapped[int] = mapped_column(Integer, default=0)

class HealthUploadRecord(Base):
    __tablename__ = "health_upload_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    record_id: Mapped[str | None] = mapped_column(String(50))
    patient_id: Mapped[str] = mapped_column(String(50), nullable=False)
    org_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    event_type: Mapped[str | None] = mapped_column(String(50))
    event_date: Mapped[date | None] = mapped_column(Date)
    upload_date: Mapped[date | None] = mapped_column(Date)
    required_item_count: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_item_count: Mapped[int] = mapped_column(Integer, default=0)

class LabResult(Base):
    __tablename__ = "lab_results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    patient_id: Mapped[str] = mapped_column(String(50), nullable=False)
    org_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    lab_date: Mapped[date | None] = mapped_column(Date)
    hba1c: Mapped[float | None] = mapped_column(Float)
    creatinine: Mapped[float | None] = mapped_column(Float)
    ldl_c: Mapped[float | None] = mapped_column(Float)
    source_record_id: Mapped[str | None] = mapped_column(String(50))

class ClaimItem(Base):
    __tablename__ = "claim_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    claim_id: Mapped[str | None] = mapped_column(String(50))
    patient_id: Mapped[str] = mapped_column(String(50), nullable=False)
    org_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    claim_date: Mapped[date | None] = mapped_column(Date)
    item_category: Mapped[str | None] = mapped_column(String(100))
    item_name: Mapped[str | None] = mapped_column(String(200))
    claim_count: Mapped[int] = mapped_column(Integer, default=0)

class AssessmentRule(Base):
    __tablename__ = "assessment_rules"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    indicator_code: Mapped[str] = mapped_column(String(50), nullable=False)
    indicator_name: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str | None] = mapped_column(String(50))
    weight: Mapped[float | None] = mapped_column(Float)
    scoring_method: Mapped[str | None] = mapped_column(String(50))
    threshold_config: Mapped[dict | None] = mapped_column(JSON)
    max_score: Mapped[float | None] = mapped_column(Float)
    explanation_template: Mapped[str | None] = mapped_column(Text)
```

- [ ] **Step 3: Create app/models/system_tables.py**

```python
from datetime import datetime
from sqlalchemy import String, Integer, Float, Boolean, Text, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class UploadSession(Base):
    __tablename__ = "upload_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_name: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    status: Mapped[str] = mapped_column(String(20), default="pending")
    file_count: Mapped[int] = mapped_column(Integer, default=0)
    total_patients: Mapped[int] = mapped_column(Integer, default=0)
    total_orgs: Mapped[int] = mapped_column(Integer, default=0)

class FieldMapping(Base):
    __tablename__ = "field_mappings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False)
    table_name: Mapped[str] = mapped_column(String(50), nullable=False)
    source_column: Mapped[str] = mapped_column(String(200), nullable=False)
    target_field: Mapped[str] = mapped_column(String(100), nullable=False)
    is_matched: Mapped[bool] = mapped_column(Boolean, default=False)
    user_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)

class QCResult(Base):
    __tablename__ = "qc_results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    table_name: Mapped[str | None] = mapped_column(String(50))
    record_id: Mapped[str | None] = mapped_column(String(50))
    field_name: Mapped[str | None] = mapped_column(String(100))
    issue_type: Mapped[str | None] = mapped_column(String(50))
    issue_detail: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[str | None] = mapped_column(String(20))

class IndicatorResult(Base):
    __tablename__ = "indicator_results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    org_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    indicator_code: Mapped[str] = mapped_column(String(50), nullable=False)
    raw_value: Mapped[float | None] = mapped_column(Float)
    city_median: Mapped[float | None] = mapped_column(Float)
    corrected_value: Mapped[float | None] = mapped_column(Float)
    score: Mapped[float | None] = mapped_column(Float)
    deduction_reason: Mapped[str | None] = mapped_column(Text)
    calculation_detail: Mapped[dict | None] = mapped_column(JSON)

class OrgAssessmentResult(Base):
    __tablename__ = "org_assessment_result"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    org_id: Mapped[str] = mapped_column(String(50), nullable=False)
    satisfaction_score: Mapped[float] = mapped_column(Float, default=0)
    upload_completeness_score: Mapped[float] = mapped_column(Float, default=0)
    core_quality_score: Mapped[float] = mapped_column(Float, default=0)
    hba1c_control_score: Mapped[float] = mapped_column(Float, default=0)
    timeliness_score: Mapped[float] = mapped_column(Float, default=0)
    diff_ratio_score: Mapped[float] = mapped_column(Float, default=0)
    additional_score: Mapped[float] = mapped_column(Float, default=0)
    base_score: Mapped[float] = mapped_column(Float, default=100)
    final_score: Mapped[float] = mapped_column(Float, default=0)
    rank: Mapped[int | None] = mapped_column(Integer)
    settlement_suggestion: Mapped[str | None] = mapped_column(String(50))
    risk_level: Mapped[str | None] = mapped_column(String(20))
```

- [ ] **Step 4: Verify tables are created**

```bash
cd backend
python -c "from app.database import init_db; init_db(); print('Tables created')"
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/
git commit -m "feat: add ORM models for 6 input tables + 6 system tables"
```

---

### Task 3: 创建样例数据

**Files:**
- Create: `backend/sample_data/patient_profile.csv`
- Create: `backend/sample_data/contract_records.csv`
- Create: `backend/sample_data/health_upload_records.csv`
- Create: `backend/sample_data/lab_results.csv`
- Create: `backend/sample_data/claim_items.csv`
- Create: `backend/sample_data/assessment_rules.csv`
- Create: `backend/sample_data/load_sample_data.py`

**Interfaces:**
- Consumes: ORM models from Task 2
- Produces: 3-5 家机构样例数据，覆盖：2 家好机构、1 家风险机构、1 家数据异常机构

- [ ] **Step 1: Create patient_profile.csv**

```csv
patient_id,age,gender,insured_type,org_id,is_elderly,complex_disease_count,is_diabetes_outpatient
P001,58,男,职工医保,ORG_A,0,1,1
P002,67,女,职工医保,ORG_A,1,2,1
P003,45,男,居民医保,ORG_A,0,0,1
P004,72,男,职工医保,ORG_A,1,3,1
P005,52,女,居民医保,ORG_A,0,1,1
P006,63,男,职工医保,ORG_A,0,0,1
P007,70,女,职工医保,ORG_A,1,2,1
P008,48,男,居民医保,ORG_A,0,0,1
P009,55,女,职工医保,ORG_A,0,1,1
P010,68,男,职工医保,ORG_A,1,0,1
P011,60,女,职工医保,ORG_B,0,1,1
P012,66,男,居民医保,ORG_B,1,2,1
P013,42,女,职工医保,ORG_B,0,0,1
P014,73,男,职工医保,ORG_B,1,3,1
P015,50,女,居民医保,ORG_B,0,1,1
P016,61,男,职工医保,ORG_B,0,0,1
P017,69,女,职工医保,ORG_B,1,1,1
P018,47,男,居民医保,ORG_B,0,0,1
P019,56,女,职工医保,ORG_B,0,2,1
P020,71,男,职工医保,ORG_B,1,0,1
P021,59,男,职工医保,ORG_C,0,1,1
P022,65,女,居民医保,ORG_C,1,2,1
P023,44,男,职工医保,ORG_C,0,0,1
P024,74,女,职工医保,ORG_C,1,3,1
P025,51,男,居民医保,ORG_C,0,1,1
P026,62,女,职工医保,ORG_C,0,0,1
P027,68,男,职工医保,ORG_C,1,1,0
P028,46,女,居民医保,ORG_C,0,0,1
P029,57,男,职工医保,ORG_C,0,2,1
P030,70,女,职工医保,ORG_C,1,0,1
```

- [ ] **Step 2: Create contract_records.csv** — 面向 ORG_A 设计高服务月数（好机构），ORG_C 设计短签（风险机构）

```csv
patient_id,org_id,contract_start_date,contract_end_date,is_active,service_months
P001,ORG_A,2025-01-01,2025-12-31,1,12
P002,ORG_A,2025-01-15,2025-12-31,1,11
P003,ORG_A,2025-02-01,2025-12-31,1,10
P004,ORG_A,2025-01-01,2025-12-31,1,12
P005,ORG_A,2025-03-01,2025-12-31,1,9
P006,ORG_A,2025-01-01,2025-12-31,1,12
P007,ORG_A,2025-01-01,2025-12-31,1,12
P008,ORG_A,2025-02-15,2025-12-31,1,10
P009,ORG_A,2025-01-01,2025-12-31,1,12
P010,ORG_A,2025-01-01,2025-12-31,1,12
P011,ORG_B,2025-01-01,2025-12-31,1,12
P012,ORG_B,2025-02-01,2025-12-31,1,10
P013,ORG_B,2025-03-15,2025-12-31,1,9
P014,ORG_B,2025-01-01,2025-12-31,1,12
P015,ORG_B,2025-04-01,2025-12-31,1,8
P016,ORG_B,2025-01-01,2025-12-31,1,12
P017,ORG_B,2025-02-01,2025-12-31,1,10
P018,ORG_B,2025-05-01,2025-12-31,1,7
P019,ORG_B,2025-01-01,2025-12-31,1,12
P020,ORG_B,2025-01-01,2025-12-31,1,12
P021,ORG_C,2025-06-01,2025-12-31,1,6
P022,ORG_C,2025-07-15,2025-12-31,1,5
P023,ORG_C,2025-08-01,2025-12-31,1,4
P024,ORG_C,2025-06-01,2025-12-31,1,6
P025,ORG_C,2025-09-01,2025-12-31,1,3
P026,ORG_C,2025-07-01,2025-12-31,1,5
P027,ORG_C,2025-08-15,2025-12-31,1,4
P028,ORG_C,2025-06-01,2025-12-31,1,6
P029,ORG_C,2025-09-15,2025-12-31,1,3
P030,ORG_C,2025-07-01,2025-12-31,1,5
```

- [ ] **Step 3: Create assessment_rules.csv**

```csv
indicator_code,indicator_name,category,weight,scoring_method,threshold_config,max_score,explanation_template
I01,短期签约服务时长占比,health_management,0.10,quantile,"{""threshold"": 6, ""method"": ""lower_is_better""}",10.00,"该机构服务月数≤6个月的患者占比为{raw_value}，全市中位数为{city_median}。"
I02,健康管理数据上传全面性,health_management,0.20,quantile,"{""method"": ""higher_is_better"", ""p90"": 100, ""p50"": 80, ""below_p50"": 60}",20.00,"该机构数据上传完整率为{raw_value}，处于全市{quantile}分位。"
I03,核心数据上传质量,health_management,0.15,quantile,"{""hba1c"": [1, 25], ""creatinine"": [1, 3500], ""ldl_c"": [0, 20]}",15.00,"三项核心数据质量合格率为{raw_value}。"
I04,糖化血红蛋白达标率,health_management,0.15,quantile,"{""普通患者"": 7.0, ""老年/复杂患者"": 7.5}",15.00,"糖化达标率为{raw_value}，普通患者阈值7.0%，老年/复杂患者阈值7.5%。"
I05,数据上传及时率,health_management,0.10,threshold,"{""max_days"": 31, ""threshold"": 0.90}",10.00,"业务发生后31天内上传的比例为{raw_value}。"
I06,差值占比,health_management,0.00,diff_ratio,"{""safe"": 0.2, ""warn"": 0.5}",0.00,"三项核心数据与医保申报差值>2的患者占比为{raw_value}。"
I07,满意度指标,satisfaction,0.30,quantile,"{}",30.00,"签约患者满意度评分为{raw_value}。"
I08,老年患者纳入,additional,0.00,bonus,"{}",3.00,"≥65岁老年患者签约占比为{raw_value}。"
I09,病情复杂患者纳入,additional,0.00,bonus,"{}",3.00,"合并≥2种门特病种患者占比为{raw_value}。"
I10,就诊患者纳入,additional,0.00,bonus,"{}",4.00,"糖尿病门特就诊患者占比为{raw_value}。"
```

- [ ] **Step 4: Create load_sample_data.py**

```python
"""Load sample CSV data into SQLite database."""
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, init_db
from app.models.input_tables import (
    PatientProfile, ContractRecord, HealthUploadRecord,
    LabResult, ClaimItem, AssessmentRule,
)

SAMPLE_DIR = os.path.dirname(os.path.abspath(__file__))

TABLE_MAP = {
    "patient_profile.csv": PatientProfile,
    "contract_records.csv": ContractRecord,
    "health_upload_records.csv": HealthUploadRecord,
    "lab_results.csv": LabResult,
    "claim_items.csv": ClaimItem,
    "assessment_rules.csv": AssessmentRule,
}

SESSION_ID = 1  # 预设 session_id

def load_all():
    init_db()
    db = SessionLocal()
    try:
        for filename, model in TABLE_MAP.items():
            filepath = os.path.join(SAMPLE_DIR, filename)
            if not os.path.exists(filepath):
                print(f"Skip {filename}: not found")
                continue
            df = pd.read_csv(filepath)
            df["upload_session_id"] = SESSION_ID
            records = df.to_dict(orient="records")
            db.bulk_insert_mappings(model, records)
            print(f"Loaded {len(records)} rows into {model.__tablename__}")
        db.commit()
        print("All sample data loaded.")
    finally:
        db.close()

if __name__ == "__main__":
    load_all()
```

- [ ] **Step 5: Run load_sample_data.py and verify**

```bash
cd backend
python sample_data/load_sample_data.py
python -c "from app.database import SessionLocal; from app.models.input_tables import PatientProfile; db=SessionLocal(); print('Patients:', db.query(PatientProfile).count()); db.close()"
```

- [ ] **Step 6: Commit**

```bash
git add backend/sample_data/
git commit -m "feat: add sample data for 3 orgs + assessment rules"
```

---

### Task 4: 初始化前端项目

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/api/index.ts`
- Create: `frontend/src/hooks/useApi.ts`

**Interfaces:**
- Produces: Vite dev server on :5173, React Router routes, Axios API client, React Query hooks, TypeScript types

- [ ] **Step 1: Initialize project with Vite**

```bash
cd frontend
npm create vite@latest . -- --template react-ts
```

- [ ] **Step 2: Install additional dependencies**

```bash
cd frontend
npm install antd @ant-design/icons echarts echarts-for-react react-router-dom @tanstack/react-query axios react-markdown
```

- [ ] **Step 3: Configure vite.config.ts — add proxy**

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 4: Create src/types/index.ts**

```typescript
// ===== 数据表类型 =====
export interface PatientProfile {
  patient_id: string; age: number; gender: string;
  insured_type: string; org_id: string;
  is_elderly: boolean; complex_disease_count: number;
  is_diabetes_outpatient: boolean;
}

export interface QCResult {
  id: number; table_name: string; record_id: string;
  field_name: string; issue_type: string;
  issue_detail: string; severity: 'error' | 'warning' | 'info';
}

export interface IndicatorDetail {
  org_id: string; indicator_code: string; raw_value: number;
  city_median: number; corrected_value: number;
  score: number; deduction_reason: string;
}

export interface OrgResult {
  org_id: string;
  satisfaction_score: number;
  upload_completeness_score: number;
  core_quality_score: number;
  hba1c_control_score: number;
  timeliness_score: number;
  additional_score: number;
  final_score: number;
  rank: number;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  settlement_suggestion: string;
}

export interface DashboardData {
  total_orgs: number; total_patients: number;
  avg_score: number; risk_org_count: number;
  qc_issue_count: number;
  settlement_summary: { full: number; partial: number; hold: number };
  top5_orgs: OrgResult[];
  bottom5_orgs: OrgResult[];
}

export interface UploadResponse {
  session_id: number;
  detected_tables: { table_name: string; columns: string[]; row_count: number }[];
  field_suggestions: { source_column: string; suggested_target_field: string; confidence: number }[];
}

export interface AgentResponse {
  answer: string;
  supporting_data: Record<string, unknown>;
  related_orgs: string[];
}
```

- [ ] **Step 5: Create src/api/index.ts**

```typescript
import axios from 'axios';

const api = axios.create({ baseURL: '/api' });

export const uploadFiles = (files: File[]) => {
  const form = new FormData();
  files.forEach(f => form.append('files', f));
  return api.post('/upload', form).then(r => r.data);
};

export const confirmUpload = (sessionId: number, mappings: Record<string, Record<string, string>>) =>
  api.post('/upload/confirm', { session_id: sessionId, mappings }).then(r => r.data);

export const fetchQCResults = (sessionId: number) =>
  api.get(`/qc/${sessionId}`).then(r => r.data);

export const calculateIndicators = (sessionId: number) =>
  api.post('/indicators/calculate', { session_id: sessionId }).then(r => r.data);

export const fetchIndicators = (sessionId: number, orgId?: string) =>
  api.get(`/indicators/${sessionId}`, { params: orgId ? { org_id: orgId } : {} }).then(r => r.data);

export const fetchOrgProfile = (orgId: string, sessionId: number) =>
  api.get(`/orgs/${orgId}`, { params: { session_id: sessionId } }).then(r => r.data);

export const askAgent = (sessionId: number, question: string, orgId?: string) =>
  api.post('/agent/ask', { session_id: sessionId, question, org_id: orgId }).then(r => r.data);

export const generateReport = (sessionId: number, reportType: 'gov' | 'org', orgId?: string) =>
  api.post('/reports/generate', { session_id: sessionId, report_type: reportType, org_id: orgId }).then(r => r.data);

export const fetchDashboard = (sessionId: number) =>
  api.get('/dashboard', { params: { session_id: sessionId } }).then(r => r.data);
```

- [ ] **Step 6: Create src/hooks/useApi.ts**

```typescript
import { useQuery, useMutation } from '@tanstack/react-query';
import * as api from '../api';

export function useDashboard(sessionId: number) {
  return useQuery({ queryKey: ['dashboard', sessionId], queryFn: () => api.fetchDashboard(sessionId) });
}

export function useQCResults(sessionId: number) {
  return useQuery({ queryKey: ['qc', sessionId], queryFn: () => api.fetchQCResults(sessionId) });
}

export function useIndicators(sessionId: number, orgId?: string) {
  return useQuery({
    queryKey: ['indicators', sessionId, orgId],
    queryFn: () => api.fetchIndicators(sessionId, orgId),
  });
}

export function useOrgProfile(orgId: string, sessionId: number) {
  return useQuery({
    queryKey: ['org', orgId, sessionId],
    queryFn: () => api.fetchOrgProfile(orgId, sessionId),
    enabled: !!orgId,
  });
}

export function useCalculateIndicators() {
  return useMutation({ mutationFn: (sessionId: number) => api.calculateIndicators(sessionId) });
}

export function useAskAgent() {
  return useMutation({
    mutationFn: (params: { sessionId: number; question: string; orgId?: string }) =>
      api.askAgent(params.sessionId, params.question, params.orgId),
  });
}

export function useGenerateReport() {
  return useMutation({
    mutationFn: (params: { sessionId: number; reportType: 'gov' | 'org'; orgId?: string }) =>
      api.generateReport(params.sessionId, params.reportType, params.orgId),
  });
}
```

- [ ] **Step 7: Create src/App.tsx with routes**

```tsx
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import AppLayout from './components/layout/AppLayout';
import DashboardPage from './pages/DashboardPage';
import DataUploadPage from './pages/DataUploadPage';
import IndicatorPage from './pages/IndicatorPage';
import OrgProfilePage from './pages/OrgProfilePage';
import AgentChatPage from './pages/AgentChatPage';
import ReportPage from './pages/ReportPage';

const queryClient = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ConfigProvider locale={zhCN}>
        <BrowserRouter>
          <Routes>
            <Route element={<AppLayout />}>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/upload" element={<DataUploadPage />} />
              <Route path="/indicators" element={<IndicatorPage />} />
              <Route path="/orgs/:id" element={<OrgProfilePage />} />
              <Route path="/agent" element={<AgentChatPage />} />
              <Route path="/reports" element={<ReportPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </ConfigProvider>
    </QueryClientProvider>
  );
}
```

- [ ] **Step 8: Update src/main.tsx**

```tsx
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

- [ ] **Step 9: Verify dev server starts**

```bash
cd frontend
npm run dev
```

Open http://localhost:5173 — should show blank page (routes exist but pages are stubs).

- [ ] **Step 10: Commit**

```bash
git add frontend/
git commit -m "feat: scaffold frontend with Vite + React + AntD + React Query"
```

---

### Task 5: 创建布局与导航

**Files:**
- Create: `frontend/src/components/layout/AppLayout.tsx`
- Create: `frontend/src/components/layout/SideMenu.tsx`
- Create: `frontend/src/index.css`

- [ ] **Step 1: Create AppLayout.tsx**

```tsx
import { Layout } from 'antd';
import { Outlet } from 'react-router-dom';
import SideMenu from './SideMenu';

const { Content, Sider } = Layout;

export default function AppLayout() {
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider collapsible breakpoint="lg" theme="dark">
        <div style={{ height: 64, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <span style={{ color: '#fff', fontSize: 18, fontWeight: 600 }}>糖策 Agent</span>
        </div>
        <SideMenu />
      </Sider>
      <Layout>
        <Content style={{ margin: 16, padding: 24, background: '#fff', borderRadius: 8, overflow: 'auto' }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}
```

- [ ] **Step 2: Create SideMenu.tsx**

```tsx
import { Menu } from 'antd';
import {
  DashboardOutlined, UploadOutlined, BarChartOutlined,
  TeamOutlined, RobotOutlined, FileTextOutlined,
} from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';

const menuItems = [
  { key: '/', icon: <DashboardOutlined />, label: '考核驾驶舱' },
  { key: '/upload', icon: <UploadOutlined />, label: '数据导入' },
  { key: '/indicators', icon: <BarChartOutlined />, label: '指标测算' },
  { key: '/agent', icon: <RobotOutlined />, label: 'Agent 对话' },
  { key: '/reports', icon: <FileTextOutlined />, label: '考核报告' },
];

export default function SideMenu() {
  const navigate = useNavigate();
  const location = useLocation();
  // 机构画像页也高亮 indicators（因为是从指标页跳转进去的）
  const selectedKey = location.pathname.startsWith('/orgs/') ? '/indicators' : location.pathname;

  return (
    <Menu
      theme="dark"
      mode="inline"
      selectedKeys={[selectedKey]}
      items={menuItems}
      onClick={({ key }) => navigate(key)}
    />
  );
}
```

- [ ] **Step 3: Create index.css with base styles**

```css
body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
#root { min-height: 100vh; }
```

- [ ] **Step 4: Create stub pages so the app renders**

Create placeholder for each page (same pattern):

```tsx
// src/pages/DashboardPage.tsx
export default function DashboardPage() { return <div>驾驶舱（待实现）</div>; }
// src/pages/DataUploadPage.tsx
export default function DataUploadPage() { return <div>数据导入（待实现）</div>; }
// src/pages/IndicatorPage.tsx
export default function IndicatorPage() { return <div>指标测算（待实现）</div>; }
// src/pages/OrgProfilePage.tsx
export default function OrgProfilePage() { return <div>机构画像（待实现）</div>; }
// src/pages/AgentChatPage.tsx
export default function AgentChatPage() { return <div>Agent 对话（待实现）</div>; }
// src/pages/ReportPage.tsx
export default function ReportPage() { return <div>考核报告（待实现）</div>; }
```

- [ ] **Step 5: Verify navigation**

```bash
cd frontend && npm run dev
```

Click each menu item → should navigate and show stub text.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/
git commit -m "feat: add layout with sidebar navigation and stub pages"
```

---

## Phase 2: 数据管线（Day 3-4）

### Task 6: 数据导入服务

**Files:**
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/schemas/upload.py`
- Create: `backend/app/utils/__init__.py`
- Create: `backend/app/utils/validators.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/data_importer.py`
- Create: `backend/app/routers/__init__.py`
- Create: `backend/app/routers/upload.py`
- Modify: `backend/app/main.py` — register router

**Interfaces:**
- Consumes: ORM models, `get_db`
- Produces: `POST /api/upload` (detect columns), `POST /api/upload/confirm` (import data)

- [ ] **Step 1: Create app/schemas/upload.py**

```python
from pydantic import BaseModel

class FieldSuggestion(BaseModel):
    source_column: str
    suggested_target_field: str
    confidence: float

class DetectedTable(BaseModel):
    table_name: str
    columns: list[str]
    row_count: int

class UploadResponse(BaseModel):
    session_id: int
    detected_tables: list[DetectedTable]
    field_suggestions: list[FieldSuggestion]

class FieldMappingItem(BaseModel):
    table_name: str
    source_column: str
    target_field: str

class ConfirmUploadRequest(BaseModel):
    session_id: int
    mappings: list[FieldMappingItem]

class ConfirmUploadResponse(BaseModel):
    session_id: int
    status: str
    imported_rows: dict[str, int]
```

- [ ] **Step 2: Create app/utils/validators.py**

```python
import re
from datetime import date

# 标准字段名列表（按表）
TARGET_FIELDS = {
    "patient_profile": ["patient_id", "age", "gender", "insured_type", "org_id", "is_elderly", "complex_disease_count", "is_diabetes_outpatient"],
    "contract_records": ["patient_id", "org_id", "contract_start_date", "contract_end_date", "is_active", "service_months"],
    "health_upload_records": ["record_id", "patient_id", "org_id", "event_type", "event_date", "upload_date", "required_item_count", "uploaded_item_count"],
    "lab_results": ["patient_id", "org_id", "lab_date", "hba1c", "creatinine", "ldl_c", "source_record_id"],
    "claim_items": ["claim_id", "patient_id", "org_id", "claim_date", "item_category", "item_name", "claim_count"],
    "assessment_rules": ["indicator_code", "indicator_name", "category", "weight", "scoring_method", "threshold_config", "max_score", "explanation_template"],
}

# 列名映射关键词（用于自动识别）
COLUMN_KEYWORDS = {
    "patient_id": ["患者", "patient", "病人"],
    "age": ["年龄", "age"],
    "gender": ["性别", "gender"],
    "org_id": ["机构", "org", "医院", "单位"],
    "contract_start_date": ["签约开始", "start_date", "生效"],
    "contract_end_date": ["签约结束", "end_date", "到期"],
    "service_months": ["服务月", "service_month"],
    "hba1c": ["糖化", "hba1c", "HbA1c"],
    "creatinine": ["肌酐", "creatinine"],
    "ldl_c": ["低密度", "ldl", "LDL"],
    "event_date": ["业务发生", "event_date", "发生日期"],
    "upload_date": ["上传", "upload_date", "填报日期"],
    "claim_count": ["申报次数", "claim_count"],
}

def suggest_field(source_column: str) -> tuple[str, float]:
    """根据列名关键词自动匹配标准字段。返回 (target_field, confidence)。"""
    src_lower = source_column.lower().strip()
    for target, keywords in COLUMN_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in src_lower:
                return target, 0.8
    return source_column.lower().replace(" ", "_"), 0.1

def infer_table_name(filename: str) -> str | None:
    """根据文件名推断表名。"""
    name_lower = filename.lower()
    if "patient" in name_lower or "患者" in name_lower: return "patient_profile"
    if "contract" in name_lower or "签约" in name_lower: return "contract_records"
    if "health" in name_lower or "upload" in name_lower or "健康" in name_lower or "管理" in name_lower: return "health_upload_records"
    if "lab" in name_lower or "检验" in name_lower: return "lab_results"
    if "claim" in name_lower or "申报" in name_lower or "医保" in name_lower: return "claim_items"
    if "rule" in name_lower or "规则" in name_lower or "考核" in name_lower: return "assessment_rules"
    return None
```

- [ ] **Step 3: Create app/services/data_importer.py**

```python
import os, pandas as pd
from sqlalchemy.orm import Session
from app.models.input_tables import (
    PatientProfile, ContractRecord, HealthUploadRecord,
    LabResult, ClaimItem, AssessmentRule,
)
from app.models.system_tables import UploadSession, FieldMapping
from app.utils.validators import suggest_field, TARGET_FIELDS

MODEL_MAP = {
    "patient_profile": PatientProfile,
    "contract_records": ContractRecord,
    "health_upload_records": HealthUploadRecord,
    "lab_results": LabResult,
    "claim_items": ClaimItem,
    "assessment_rules": AssessmentRule,
}

class DataImporter:
    def __init__(self, db: Session):
        self.db = db

    def create_session(self, files: list[str]) -> dict:
        """Create upload session, detect tables and suggest field mappings."""
        session = UploadSession(status="pending", file_count=len(files))
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)

        detected_tables = []
        field_suggestions = []

        for filepath in files:
            filename = os.path.basename(filepath)
            df = self._read_file(filepath)
            table_name = self._infer_table(df, filename)

            detected_tables.append({
                "table_name": table_name or filename,
                "columns": list(df.columns),
                "row_count": len(df),
            })

            for col in df.columns:
                target, conf = suggest_field(col)
                field_suggestions.append({
                    "source_column": col,
                    "suggested_target_field": target,
                    "confidence": conf,
                })

                # 持久化字段映射
                self.db.add(FieldMapping(
                    upload_session_id=session.id,
                    table_name=table_name or filename,
                    source_column=col,
                    target_field=target,
                    is_matched=conf >= 0.8,
                    user_confirmed=False,
                ))

        self.db.commit()
        return {
            "session_id": session.id,
            "detected_tables": detected_tables,
            "field_suggestions": field_suggestions,
        }

    def confirm_and_import(self, session_id: int, mappings: list[dict]) -> dict:
        """Confirm field mappings and import data into database."""
        session = self.db.query(UploadSession).filter_by(id=session_id).first()
        if not session:
            raise ValueError("Session not found")

        # 更新字段映射确认状态
        for m in mappings:
            fm = self.db.query(FieldMapping).filter_by(
                upload_session_id=session_id,
                table_name=m["table_name"],
                source_column=m["source_column"],
            ).first()
            if fm:
                fm.target_field = m["target_field"]
                fm.user_confirmed = True

        imported_rows = {}

        # 按表分组导入（此处映射已确认，实际文件已在 create_session 时解析）
        # 生产环境中应重新读取文件，这里简化处理
        session.status = "done"
        self.db.commit()

        return {
            "session_id": session_id,
            "status": "done",
            "imported_rows": imported_rows,
        }

    def _read_file(self, filepath: str) -> pd.DataFrame:
        ext = os.path.splitext(filepath)[1].lower()
        if ext == ".csv":
            return pd.read_csv(filepath)
        elif ext in (".xlsx", ".xls"):
            return pd.read_excel(filepath)
        raise ValueError(f"Unsupported file type: {ext}")

    def _infer_table(self, df: pd.DataFrame, filename: str) -> str | None:
        from app.utils.validators import infer_table_name
        table = infer_table_name(filename)
        if table:
            return table
        # 按列名推断
        cols = set(c.lower() for c in df.columns)
        if "hba1c" in cols or "creatinine" in cols: return "lab_results"
        if "contract_start_date" in cols or "service_months" in cols: return "contract_records"
        if "claim_count" in cols or "claim_date" in cols: return "claim_items"
        if "is_elderly" in cols: return "patient_profile"
        return None
```

- [ ] **Step 4: Create app/routers/upload.py**

```python
import shutil, os
from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.data_importer import DataImporter
from app.schemas.upload import ConfirmUploadRequest, ConfirmUploadResponse, UploadResponse
from app.config import config

router = APIRouter(prefix="/api/upload", tags=["upload"])

@router.post("", response_model=UploadResponse)
async def upload_files(files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    saved_paths = []
    for f in files:
        path = os.path.join(config.UPLOAD_DIR, f.filename)
        with open(path, "wb") as buf:
            shutil.copyfileobj(f.file, buf)
        saved_paths.append(path)
    importer = DataImporter(db)
    return importer.create_session(saved_paths)

@router.post("/confirm", response_model=ConfirmUploadResponse)
async def confirm_upload(req: ConfirmUploadRequest, db: Session = Depends(get_db)):
    importer = DataImporter(db)
    mappings = [m.model_dump() for m in req.mappings]
    return importer.confirm_and_import(req.session_id, mappings)
```

- [ ] **Step 5: Register router in app/main.py**

Add these lines after the health check endpoint:

```python
from app.routers import upload, indicators, orgs, agent, reports, dashboard
app.include_router(upload.router)
# Others will be registered as they're created
```

- [ ] **Step 6: Test with curl**

```bash
# Start backend
cd backend && uvicorn app.main:app --reload --port 8000

# In another terminal:
curl -X POST http://localhost:8000/api/upload \
  -F "files=@sample_data/patient_profile.csv" \
  -F "files=@sample_data/lab_results.csv"
```

Expected: JSON with session_id, detected_tables, field_suggestions.

- [ ] **Step 7: Commit**

```bash
git add backend/app/schemas/ backend/app/utils/ backend/app/services/ backend/app/routers/
git commit -m "feat: add data import service with field detection and mapping"
```

---

### Task 7: 数据质控引擎

**Files:**
- Create: `backend/app/services/qc_engine.py`
- Modify: `backend/app/routers/upload.py` — add QC endpoint

**Interfaces:**
- Consumes: ORM models, `get_db`
- Produces: QC results stored in `qc_results` table, `GET /api/qc/{session_id}`

- [ ] **Step 1: Create app/services/qc_engine.py**

```python
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.models.input_tables import (
    PatientProfile, ContractRecord, HealthUploadRecord,
    LabResult, ClaimItem,
)
from app.models.system_tables import QCResult

class QCEngine:
    def __init__(self, db: Session):
        self.db = db
        self.issues: list[dict] = []

    def run_all(self, session_id: int) -> list[dict]:
        """Run all QC checks for a session."""
        self.issues.clear()
        self._check_missing_fields(session_id)
        self._check_lab_ranges(session_id)
        self._check_upload_timeliness(session_id)
        self._check_date_consistency(session_id)
        self._check_diff_ratio(session_id)
        self._save_results(session_id)
        return self.issues

    def _add_issue(self, session_id: int, table: str, record_id: str,
                   field: str, issue_type: str, detail: str, severity: str):
        self.issues.append({
            "upload_session_id": session_id,
            "table_name": table,
            "record_id": str(record_id),
            "field_name": field,
            "issue_type": issue_type,
            "issue_detail": detail,
            "severity": severity,
        })

    def _check_missing_fields(self, session_id: int):
        """Check required fields are not null."""
        # patient_profile
        patients = self.db.query(PatientProfile).filter_by(upload_session_id=session_id).all()
        for p in patients:
            if not p.org_id:
                self._add_issue(session_id, "patient_profile", p.patient_id, "org_id", "missing", "缺少机构ID", "error")
            if p.age is None:
                self._add_issue(session_id, "patient_profile", p.patient_id, "age", "missing", "缺少年龄", "warning")

        # lab_results
        labs = self.db.query(LabResult).filter_by(upload_session_id=session_id).all()
        for lab in labs:
            for field in ["hba1c", "creatinine", "ldl_c"]:
                if getattr(lab, field) is None:
                    self._add_issue(session_id, "lab_results", lab.patient_id, field, "missing", f"缺少{field}", "warning")

        # health_upload_records
        records = self.db.query(HealthUploadRecord).filter_by(upload_session_id=session_id).all()
        for r in records:
            if not r.event_date:
                self._add_issue(session_id, "health_upload_records", r.patient_id, "event_date", "missing", "缺少业务发生日期", "error")
            if not r.upload_date:
                self._add_issue(session_id, "health_upload_records", r.patient_id, "upload_date", "missing", "缺少上传日期", "error")

    def _check_lab_ranges(self, session_id: int):
        """Check lab values are in reasonable ranges."""
        labs = self.db.query(LabResult).filter_by(upload_session_id=session_id).all()
        for lab in labs:
            if lab.hba1c is not None and (lab.hba1c < 1 or lab.hba1c > 25):
                self._add_issue(session_id, "lab_results", lab.patient_id, "hba1c", "out_of_range",
                    f"糖化血红蛋白={lab.hba1c}，合理区间[1, 25]", "error")
            if lab.creatinine is not None and (lab.creatinine < 1 or lab.creatinine > 3500):
                self._add_issue(session_id, "lab_results", lab.patient_id, "creatinine", "out_of_range",
                    f"肌酐={lab.creatinine}，合理区间[1, 3500]", "error")
            if lab.ldl_c is not None and (lab.ldl_c < 0 or lab.ldl_c > 20):
                self._add_issue(session_id, "lab_results", lab.patient_id, "ldl_c", "out_of_range",
                    f"低密度脂蛋白={lab.ldl_c}，合理区间[0, 20]", "error")

    def _check_upload_timeliness(self, session_id: int):
        """Check if upload is within 31 days of event."""
        records = self.db.query(HealthUploadRecord).filter_by(upload_session_id=session_id).all()
        for r in records:
            if r.event_date and r.upload_date:
                days = (r.upload_date - r.event_date).days
                if days > 31:
                    self._add_issue(session_id, "health_upload_records", r.patient_id, "upload_date",
                        "date_error", f"上传延迟{days}天（业务日期{r.event_date}，上传日期{r.upload_date}）", "warning")

    def _check_date_consistency(self, session_id: int):
        """Check contract date consistency."""
        contracts = self.db.query(ContractRecord).filter_by(upload_session_id=session_id).all()
        for c in contracts:
            if c.contract_start_date and c.contract_end_date:
                if c.contract_start_date > c.contract_end_date:
                    self._add_issue(session_id, "contract_records", c.patient_id, "contract_end_date",
                        "date_error", f"签约结束日期早于开始日期", "error")

    def _check_diff_ratio(self, session_id: int):
        """Calculate diff ratio per org. Results are saved in indicator engine, not here."""
        pass  # 差值占比在指标计算引擎中处理

    def _save_results(self, session_id: int):
        """Persist QC issues to database."""
        for issue in self.issues:
            self.db.add(QCResult(**issue))
        self.db.commit()
```

- [ ] **Step 2: Add QC endpoint to routers/upload.py**

```python
from app.services.qc_engine import QCEngine

@router.get("/qc/{session_id}")
def get_qc_results(session_id: int, db: Session = Depends(get_db)):
    qc = QCEngine(db)
    results = qc.run_all(session_id)
    severity_counts = {"error": 0, "warning": 0, "info": 0}
    type_counts = {}
    for r in results:
        severity_counts[r["severity"]] = severity_counts.get(r["severity"], 0) + 1
        type_counts[r["issue_type"]] = type_counts.get(r["issue_type"], 0) + 1
    return {
        "summary": {"total_issues": len(results), "by_severity": severity_counts, "by_type": type_counts},
        "details": results,
    }
```

- [ ] **Step 3: Test**

```bash
# Load sample data first
cd backend && python sample_data/load_sample_data.py
# Then test
curl http://localhost:8000/api/qc/1
```

Expected: QC issues detected (especially if sample data has intentional anomalies).

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/qc_engine.py backend/app/routers/upload.py
git commit -m "feat: add QC engine with 5 validation checks"
```

---

### Task 8: 指标计算引擎

**Files:**
- Create: `backend/app/services/indicator_engine.py`

**Interfaces:**
- Consumes: ORM models, `get_db`
- Produces: 7 indicator values per org stored in `indicator_results`

- [ ] **Step 1: Create indicator_engine.py**

```python
import pandas as pd
from sqlalchemy.orm import Session
from app.models.input_tables import (
    PatientProfile, ContractRecord, HealthUploadRecord,
    LabResult, ClaimItem, AssessmentRule,
)
from app.models.system_tables import IndicatorResult, OrgAssessmentResult

class IndicatorEngine:
    """Calculates all 7 core indicators per organization."""

    SHORT_SERVICE_THRESHOLD = 6  # months

    def __init__(self, db: Session):
        self.db = db

    def calculate_all(self, session_id: int) -> dict:
        orgs = self._get_orgs(session_id)
        rules = self._get_rules()

        all_results = []
        for org_id in orgs:
            results = {}
            results["short_service_ratio"] = self._calc_short_service(session_id, org_id)
            results["upload_completeness"] = self._calc_upload_completeness(session_id, org_id)
            results["core_quality"] = self._calc_core_quality(session_id, org_id)
            results["hba1c_control"] = self._calc_hba1c_control(session_id, org_id)
            results["timeliness"] = self._calc_timeliness(session_id, org_id)
            results["diff_ratio"] = self._calc_diff_ratio(session_id, org_id)
            results["additional"] = self._calc_additional(session_id, org_id)
            all_results.append({"org_id": org_id, **results})

        # Calculate city medians for correction
        city_medians = self._calc_city_medians(all_results)

        # Save to database
        self._save_results(session_id, all_results, city_medians)

        return {"org_count": len(orgs), "city_medians": city_medians, "results": all_results}

    def _get_orgs(self, session_id: int) -> list[str]:
        patients = self.db.query(PatientProfile.org_id).filter_by(
            upload_session_id=session_id).distinct().all()
        return [p[0] for p in patients]

    def _get_rules(self) -> dict:
        rules = self.db.query(AssessmentRule).all()
        return {r.indicator_code: r for r in rules}

    def _calc_short_service(self, session_id: int, org_id: str) -> dict:
        contracts = self.db.query(ContractRecord).filter_by(
            upload_session_id=session_id, org_id=org_id).all()
        if not contracts:
            return {"raw_value": 0, "detail": "无签约记录"}
        total = len(contracts)
        short = sum(1 for c in contracts if c.service_months <= self.SHORT_SERVICE_THRESHOLD)
        return {"raw_value": round(short / total, 4) if total > 0 else 0, "total": total, "short_count": short}

    def _calc_upload_completeness(self, session_id: int, org_id: str) -> dict:
        records = self.db.query(HealthUploadRecord).filter_by(
            upload_session_id=session_id, org_id=org_id).all()
        if not records:
            return {"raw_value": 0, "detail": "无上传记录"}
        total = len(records)
        complete = sum(1 for r in records if r.uploaded_item_count == r.required_item_count)
        return {"raw_value": round(complete / total, 4) if total > 0 else 0, "total": total, "complete": complete}

    def _calc_core_quality(self, session_id: int, org_id: str) -> dict:
        """Check hba1c, creatinine, ldl_c within valid ranges."""
        labs = self.db.query(LabResult).filter_by(
            upload_session_id=session_id, org_id=org_id).all()
        if not labs:
            return {"raw_value": 0, "detail": "无检验记录"}
        total = 0
        valid = 0
        for lab in labs:
            for field, lo, hi in [("hba1c", 1, 25), ("creatinine", 1, 3500), ("ldl_c", 0, 20)]:
                val = getattr(lab, field)
                if val is not None:
                    total += 1
                    if lo <= val <= hi:
                        valid += 1
        return {"raw_value": round(valid / total, 4) if total > 0 else 0, "total": total, "valid": valid}

    def _calc_hba1c_control(self, session_id: int, org_id: str) -> dict:
        """Calculate hba1c control rate with different thresholds per patient type."""
        labs = self.db.query(LabResult).filter_by(
            upload_session_id=session_id, org_id=org_id).all()
        if not labs:
            return {"raw_value": 0, "detail": "无检验记录"}

        patient_ids = list(set(lab.patient_id for lab in labs))
        patients = self.db.query(PatientProfile).filter(
            PatientProfile.patient_id.in_(patient_ids),
            PatientProfile.upload_session_id == session_id,
        ).all()
        patient_map = {p.patient_id: p for p in patients}

        total = 0
        controlled = 0
        for lab in labs:
            if lab.hba1c is None or (lab.hba1c < 1 or lab.hba1c > 25):
                continue  # 质量不达标，不计入
            total += 1
            p = patient_map.get(lab.patient_id)
            threshold = 7.5 if (p and (p.is_elderly or p.complex_disease_count >= 2)) else 7.0
            if lab.hba1c <= threshold:
                controlled += 1

        return {"raw_value": round(controlled / total, 4) if total > 0 else 0, "total": total, "controlled": controlled}

    def _calc_timeliness(self, session_id: int, org_id: str) -> dict:
        records = self.db.query(HealthUploadRecord).filter_by(
            upload_session_id=session_id, org_id=org_id).all()
        total = 0
        timely = 0
        for r in records:
            if r.event_date and r.upload_date:
                total += 1
                if (r.upload_date - r.event_date).days <= 31:
                    timely += 1
        return {"raw_value": round(timely / total, 4) if total > 0 else 0, "total": total, "timely": timely}

    def _calc_diff_ratio(self, session_id: int, org_id: str) -> dict:
        """Compare lab upload count vs claim count per patient."""
        # Lab upload counts per patient
        lab_counts = {}
        labs = self.db.query(LabResult).filter_by(
            upload_session_id=session_id, org_id=org_id).all()
        for lab in labs:
            lab_counts[lab.patient_id] = lab_counts.get(lab.patient_id, 0) + 1

        # Claim counts per patient
        claim_counts = {}
        claims = self.db.query(ClaimItem).filter_by(
            upload_session_id=session_id, org_id=org_id).all()
        for c in claims:
            claim_counts[c.patient_id] = claim_counts.get(c.patient_id, 0) + c.claim_count

        all_patients = set(list(lab_counts.keys()) + list(claim_counts.keys()))
        if not all_patients:
            return {"raw_value": 0, "detail": "无数据"}

        diff_count = 0
        for pid in all_patients:
            diff = abs(lab_counts.get(pid, 0) - claim_counts.get(pid, 0))
            if diff > 2:
                diff_count += 1

        return {"raw_value": round(diff_count / len(all_patients), 4), "diff_patients": diff_count, "total_patients": len(all_patients)}

    def _calc_additional(self, session_id: int, org_id: str) -> dict:
        """Calculate additional evaluation items."""
        patients = self.db.query(PatientProfile).filter_by(
            upload_session_id=session_id, org_id=org_id).all()
        if not patients:
            return {"elderly_ratio": 0, "complex_ratio": 0, "outpatient_ratio": 0}
        n = len(patients)
        elderly = sum(1 for p in patients if p.is_elderly) / n
        complex_d = sum(1 for p in patients if p.complex_disease_count >= 2) / n
        outpatient = sum(1 for p in patients if p.is_diabetes_outpatient) / n
        return {"elderly_ratio": round(elderly, 4), "complex_ratio": round(complex_d, 4), "outpatient_ratio": round(outpatient, 4)}

    def _calc_city_medians(self, all_results: list[dict]) -> dict:
        keys = ["short_service_ratio", "upload_completeness", "core_quality", "hba1c_control", "timeliness"]
        medians = {}
        for key in keys:
            vals = [r[key]["raw_value"] for r in all_results if r[key].get("raw_value", 0) != 0 or True]
            if vals:
                medians[key] = round(sorted(vals)[len(vals) // 2], 4)
        return medians

    def _save_results(self, session_id: int, all_results: list[dict], city_medians: dict):
        indicator_map = {
            "short_service_ratio": "I01", "upload_completeness": "I02",
            "core_quality": "I03", "hba1c_control": "I04",
            "timeliness": "I05", "diff_ratio": "I06",
        }
        for r in all_results:
            for key, code in indicator_map.items():
                val = r[key]
                median = city_medians.get(key, 0)
                self.db.add(IndicatorResult(
                    upload_session_id=session_id,
                    org_id=r["org_id"],
                    indicator_code=code,
                    raw_value=val["raw_value"],
                    city_median=median,
                    corrected_value=val["raw_value"],  # correction done in scoring engine
                    score=0,  # will be set by scoring engine
                    calculation_detail=val,
                ))
        self.db.commit()
```

- [ ] **Step 2: Test indicator calculation**

```bash
cd backend
python -c "
from app.database import SessionLocal
from app.services.indicator_engine import IndicatorEngine
db = SessionLocal()
engine = IndicatorEngine(db)
result = engine.calculate_all(1)
print('Orgs:', result['org_count'])
print('City medians:', result['city_medians'])
db.close()
"
```

- [ ] **Step 3: Commit**

```bash
git add backend/app/services/indicator_engine.py
git commit -m "feat: add indicator calculation engine for 7 core indicators"
```

---

### Task 9: 评分引擎

**Files:**
- Create: `backend/app/services/scoring_engine.py`

**Interfaces:**
- Consumes: IndicatorEngine results
- Produces: final scores and ranks in `org_assessment_result`

- [ ] **Step 1: Create scoring_engine.py**

```python
from sqlalchemy.orm import Session
from app.models.system_tables import IndicatorResult, OrgAssessmentResult

class ScoringEngine:
    """Calculates final scores using quantile-based grading and diff-ratio deduction."""

    SATISFACTION_WEIGHT = 0.30
    HEALTH_MGMT_WEIGHT = 0.70

    # Indicator weights within health management
    INDICATOR_WEIGHTS = {
        "I01": 0.10, "I02": 0.20, "I03": 0.15,
        "I04": 0.15, "I05": 0.10,
    }

    ADDITIONAL_MAX = {
        "I08": 3.0, "I09": 3.0, "I10": 4.0,  # elderly, complex, outpatient
    }

    def calculate(self, session_id: int) -> dict:
        # Get all indicator results
        indicators = self.db.query(IndicatorResult).filter_by(
            upload_session_id=session_id).all()

        # Group by org
        org_data: dict[str, dict[str, list[IndicatorResult]]] = {}
        for ind in indicators:
            org_data.setdefault(ind.org_id, {}).setdefault(ind.indicator_code, []).append(ind)

        # Calculate scores for each org
        org_scores = []
        for org_id, inds in org_data.items():
            scores = self._score_org(org_id, inds, indicators)
            org_scores.append(scores)

        # Rank
        org_scores.sort(key=lambda x: x["final_score"], reverse=True)
        for i, s in enumerate(org_scores):
            s["rank"] = i + 1

        # Determine risk levels and settlement suggestions
        for s in org_scores:
            score = s["final_score"]
            if score < 50:
                s["risk_level"] = "critical"
                s["settlement_suggestion"] = "protocol_risk"
            elif score < 70:
                s["risk_level"] = "high"
                s["settlement_suggestion"] = "partial"
            elif score < 85:
                s["risk_level"] = "medium"
                s["settlement_suggestion"] = "full"
            else:
                s["risk_level"] = "low"
                s["settlement_suggestion"] = "full"

        self._save_org_results(session_id, org_scores)
        return {"org_count": len(org_scores), "results": org_scores}

    def _score_org(self, org_id: str, inds: dict, all_indicators: list) -> dict:
        """Score a single organization."""
        # Calculate quantile-based score for each indicator
        indicator_scores = {}

        for code, weight in self.INDICATOR_WEIGHTS.items():
            ind_list = inds.get(code, [])
            if not ind_list:
                indicator_scores[code] = 0
                continue
            ind = ind_list[0]  # One result per org per indicator
            # Quantile scoring: compare against all orgs
            all_vals = [i.raw_value for i in all_indicators if i.indicator_code == code and i.raw_value is not None]
            if not all_vals:
                q_score = 50
            else:
                all_vals.sort()
                rank = sum(1 for v in all_vals if v <= ind.raw_value)
                percentile = rank / len(all_vals)
                # Higher is better for most indicators; lower is better for I01 (short service)
                if code == "I01":  # lower is better
                    percentile = 1 - percentile
                q_score = 60 + 40 * percentile  # 60-100 range
            indicator_scores[code] = round(q_score, 2)

        # Satisfaction score (I07)
        sat_ind = inds.get("I07", [None])[0]
        sat_score_rate = 0.8  # default
        if sat_ind and sat_ind.raw_value:
            sat_score_rate = min(sat_ind.raw_value, 1.0)
        satisfaction_score = 100 * self.SATISFACTION_WEIGHT * sat_score_rate

        # Health management score
        health_weighted = sum(indicator_scores.get(code, 0) * weight for code, weight in self.INDICATOR_WEIGHTS.items())
        health_score = 100 * self.HEALTH_MGMT_WEIGHT * (health_weighted / 100)

        # Diff ratio deduction
        diff_ind = inds.get("I06", [None])[0]
        diff_p = diff_ind.raw_value if diff_ind else 0
        if diff_p > 0.50:
            health_score = 0
        elif diff_p > 0.20:
            health_score *= (1 - diff_p)

        # Additional scores
        additional_score = 0
        for code, max_score in self.ADDITIONAL_MAX.items():
            add_ind = inds.get(code, [None])[0]
            if add_ind and add_ind.raw_value:
                additional_score += min(add_ind.raw_value * max_score, max_score)

        final_score = min(satisfaction_score + health_score + additional_score, 100)

        return {
            "org_id": org_id,
            "satisfaction_score": round(satisfaction_score, 2),
            "upload_completeness_score": indicator_scores.get("I02", 0),
            "core_quality_score": indicator_scores.get("I03", 0),
            "hba1c_control_score": indicator_scores.get("I04", 0),
            "timeliness_score": indicator_scores.get("I05", 0),
            "diff_ratio_score": diff_p,
            "additional_score": round(additional_score, 2),
            "base_score": 100,
            "final_score": round(final_score, 2),
        }

    def _save_org_results(self, session_id: int, org_scores: list[dict]):
        for s in org_scores:
            existing = self.db.query(OrgAssessmentResult).filter_by(
                upload_session_id=session_id, org_id=s["org_id"]).first()
            if existing:
                for k, v in s.items():
                    setattr(existing, k, v)
            else:
                self.db.add(OrgAssessmentResult(upload_session_id=session_id, **s))
        self.db.commit()


def run_scoring(db: Session, session_id: int) -> dict:
    engine = ScoringEngine()
    engine.db = db
    return engine.calculate(session_id)
```

- [ ] **Step 2: Test scoring**

```bash
cd backend
python -c "
from app.database import SessionLocal
from app.services.indicator_engine import IndicatorEngine
from app.services.scoring_engine import run_scoring
db = SessionLocal()
engine = IndicatorEngine(db)
engine.calculate_all(1)
result = run_scoring(db, 1)
for r in result['results']:
    print(f\"{r['org_id']}: {r['final_score']} ({r['risk_level']})\")
db.close()
"
```

- [ ] **Step 3: Commit**

```bash
git add backend/app/services/scoring_engine.py
git commit -m "feat: add scoring engine with quantile grading and diff-ratio deduction"
```

---

## Phase 3: 前端页面（Day 5-6）

### Task 10: 驾驶舱页面

**Files:**
- Create: `frontend/src/components/dashboard/StatCardGroup.tsx`
- Create: `frontend/src/components/dashboard/ScoreDistributionChart.tsx`
- Modify: `frontend/src/pages/DashboardPage.tsx`

- [ ] **Step 1: Create StatCardGroup.tsx**

```tsx
import { Row, Col, Card, Statistic } from 'antd';
import { TeamOutlined, TrophyOutlined, AlertOutlined, WarningOutlined } from '@ant-design/icons';

interface Props {
  totalOrgs: number;
  totalPatients: number;
  avgScore: number;
  riskOrgCount: number;
  qcIssueCount: number;
}

export default function StatCardGroup({ totalOrgs, totalPatients, avgScore, riskOrgCount, qcIssueCount }: Props) {
  return (
    <Row gutter={[16, 16]}>
      <Col xs={12} sm={8} lg={4}><Card><Statistic title="机构总数" value={totalOrgs} prefix={<TeamOutlined />} /></Card></Col>
      <Col xs={12} sm={8} lg={4}><Card><Statistic title="签约患者" value={totalPatients} /></Card></Col>
      <Col xs={12} sm={8} lg={4}><Card><Statistic title="平均得分" value={avgScore} precision={1} prefix={<TrophyOutlined />} suffix="分" /></Card></Col>
      <Col xs={12} sm={8} lg={4}><Card><Statistic title="风险机构" value={riskOrgCount} prefix={<AlertOutlined />} valueStyle={{ color: riskOrgCount > 0 ? '#cf1322' : undefined }} /></Card></Col>
      <Col xs={12} sm={8} lg={4}><Card><Statistic title="数据异常" value={qcIssueCount} prefix={<WarningOutlined />} valueStyle={{ color: qcIssueCount > 0 ? '#faad14' : undefined }} /></Card></Col>
      <Col xs={12} sm={8} lg={4}><Card><Statistic title="全量兑现" value="-" /></Card></Col>
    </Row>
  );
}
```

- [ ] **Step 2: Create ScoreDistributionChart.tsx**

```tsx
import ReactECharts from 'echarts-for-react';

interface Props { data: { org_id: string; final_score: number }[] }

export default function ScoreDistributionChart({ data }: Props) {
  const option = {
    title: { text: '机构得分分布', left: 'center' },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: data.map(d => d.org_id), axisLabel: { rotate: 30 } },
    yAxis: { type: 'value', min: 0, max: 100, name: '得分' },
    series: [{
      type: 'bar', data: data.map(d => d.final_score),
      itemStyle: { color: (p: any) => p.value < 50 ? '#cf1322' : p.value < 70 ? '#faad14' : '#52c41a' },
      markLine: { data: [{ type: 'average', name: '平均分' }] },
    }],
  };
  return <ReactECharts option={option} style={{ height: 400 }} />;
}
```

- [ ] **Step 3: Replace DashboardPage.tsx**

```tsx
import { Typography, Table, Tag } from 'antd';
import { useDashboard } from '../hooks/useApi';
import StatCardGroup from '../components/dashboard/StatCardGroup';
import ScoreDistributionChart from '../components/dashboard/ScoreDistributionChart';
import { useNavigate } from 'react-router-dom';
import { OrgResult } from '../types';

const { Title } = Typography;

export default function DashboardPage() {
  const { data, isLoading } = useDashboard(1);
  const navigate = useNavigate();

  if (isLoading || !data) return <div>加载中...</div>;

  const riskColumns = [
    { title: '排名', dataIndex: 'rank', key: 'rank' },
    { title: '机构', dataIndex: 'org_id', key: 'org_id', render: (id: string) => <a onClick={() => navigate(`/orgs/${id}`)}>{id}</a> },
    { title: '得分', dataIndex: 'final_score', key: 'final_score', sorter: (a: OrgResult, b: OrgResult) => a.final_score - b.final_score },
    { title: '风险等级', dataIndex: 'risk_level', key: 'risk_level', render: (r: string) => {
      const colors: Record<string, string> = { low: 'green', medium: 'orange', high: 'red', critical: 'red' };
      return <Tag color={colors[r]}>{r}</Tag>;
    }},
    { title: '兑现建议', dataIndex: 'settlement_suggestion', key: 'settlement_suggestion' },
  ];

  return (
    <div>
      <Title level={3}>考核驾驶舱</Title>
      <StatCardGroup
        totalOrgs={data.total_orgs}
        totalPatients={data.total_patients}
        avgScore={data.avg_score}
        riskOrgCount={data.risk_org_count}
        qcIssueCount={data.qc_issue_count}
      />
      <div style={{ marginTop: 24 }}>
        <ScoreDistributionChart data={[...(data.top5_orgs || []), ...(data.bottom5_orgs || [])]} />
      </div>
      <div style={{ marginTop: 24 }}>
        <Title level={4}>风险机构</Title>
        <Table dataSource={data.bottom5_orgs || []} columns={riskColumns} rowKey="org_id" size="small" />
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/dashboard/ frontend/src/pages/DashboardPage.tsx
git commit -m "feat: add dashboard page with stat cards and score chart"
```

---

### Task 11: 数据导入页面

**Files:**
- Create: `frontend/src/components/upload/FileDropZone.tsx`
- Create: `frontend/src/components/upload/FieldMappingPanel.tsx`
- Create: `frontend/src/components/upload/QCResultPanel.tsx`
- Modify: `frontend/src/pages/DataUploadPage.tsx`

- [ ] **Step 1: Create FileDropZone.tsx**

```tsx
import { Upload, message, Button } from 'antd';
import { InboxOutlined } from '@ant-design/icons';
import type { UploadFile } from 'antd';

const { Dragger } = Upload;

interface Props {
  onFilesSelected: (files: File[]) => void;
  loading: boolean;
}

export default function FileDropZone({ onFilesSelected, loading }: Props) {
  const props = {
    name: 'files',
    multiple: true,
    accept: '.csv,.xlsx,.xls',
    beforeUpload: (file: File) => false, // Prevent auto-upload
    onChange(info: { fileList: UploadFile[] }) {
      const files = info.fileList.filter(f => f.originFileObj).map(f => f.originFileObj as File);
      if (files.length > 0) {
        onFilesSelected(files);
      }
    },
    onDrop() { message.info('松开以添加文件'); },
  };

  return (
    <Dragger {...props} disabled={loading}>
      <p className="ant-upload-drag-icon"><InboxOutlined /></p>
      <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
      <p className="ant-upload-hint">支持 CSV / Excel 格式，可同时上传多个文件</p>
    </Dragger>
  );
}
```

- [ ] **Step 2: Create DataUploadPage.tsx**

```tsx
import { useState } from 'react';
import { Typography, Steps, Table, Tag, Button, message, Space } from 'antd';
import FileDropZone from '../components/upload/FileDropZone';
import { uploadFiles, confirmUpload, fetchQCResults } from '../api';
import { UploadResponse, QCResult } from '../types';

const { Title } = Typography;

export default function DataUploadPage() {
  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [uploadResult, setUploadResult] = useState<UploadResponse | null>(null);
  const [qcData, setQCData] = useState<{ summary: any; details: QCResult[] } | null>(null);

  const handleFiles = async (files: File[]) => {
    setLoading(true);
    try {
      const result = await uploadFiles(files);
      setUploadResult(result);
      setStep(1);
      message.success(`识别到 ${result.detected_tables.length} 张数据表`);
    } catch (e) {
      message.error('上传失败');
    }
    setLoading(false);
  };

  const handleConfirm = async () => {
    setLoading(true);
    try {
      await confirmUpload(uploadResult!.session_id, []);
      const qc = await fetchQCResults(uploadResult!.session_id);
      setQCData(qc);
      setStep(2);
      message.success(`导入完成，发现 ${qc.summary.total_issues} 个数据问题`);
    } catch (e) {
      message.error('导入失败');
    }
    setLoading(false);
  };

  const qcColumns = [
    { title: '数据表', dataIndex: 'table_name', key: 'table_name' },
    { title: '记录ID', dataIndex: 'record_id', key: 'record_id' },
    { title: '字段', dataIndex: 'field_name', key: 'field_name' },
    { title: '问题类型', dataIndex: 'issue_type', key: 'issue_type' },
    { title: '问题详情', dataIndex: 'issue_detail', key: 'issue_detail' },
    { title: '严重程度', dataIndex: 'severity', key: 'severity', render: (s: string) => {
      const colors: Record<string, string> = { error: 'red', warning: 'orange', info: 'blue' };
      return <Tag color={colors[s]}>{s}</Tag>;
    }},
  ];

  return (
    <div>
      <Title level={3}>数据导入</Title>
      <Steps current={step} style={{ marginBottom: 24 }} items={[
        { title: '上传文件' }, { title: '确认字段映射' }, { title: '质控结果' },
      ]} />

      {step === 0 && <FileDropZone onFilesSelected={handleFiles} loading={loading} />}

      {step >= 1 && uploadResult && (
        <div>
          <Title level={5}>识别的数据表</Title>
          <Table
            dataSource={uploadResult.detected_tables}
            columns={[
              { title: '表名', dataIndex: 'table_name', key: 'table_name' },
              { title: '行数', dataIndex: 'row_count', key: 'row_count' },
              { title: '列名', dataIndex: 'columns', key: 'columns', render: (cols: string[]) => cols.join(', ') },
            ]}
            rowKey="table_name"
            size="small"
            style={{ marginBottom: 16 }}
          />
          <Button type="primary" onClick={handleConfirm} loading={loading}>
            确认并导入
          </Button>
        </div>
      )}

      {step >= 2 && qcData && (
        <div style={{ marginTop: 16 }}>
          <Title level={5}>数据质控结果（{qcData.summary.total_issues} 个问题）</Title>
          <Table dataSource={qcData.details} columns={qcColumns} rowKey="id" size="small" />
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/upload/ frontend/src/pages/DataUploadPage.tsx
git commit -m "feat: add data upload page with drag-drop, field detection, and QC results"
```

---

### Task 12: 指标测算页面

**Files:**
- Create: `frontend/src/components/indicators/RankingTable.tsx`
- Create: `frontend/src/components/indicators/IndicatorBarChart.tsx`
- Modify: `frontend/src/pages/IndicatorPage.tsx`

- [ ] **Step 1: Create RankingTable.tsx**

```tsx
import { Table, Tag } from 'antd';
import { useNavigate } from 'react-router-dom';
import type { OrgResult } from '../../types';

interface Props { data: OrgResult[]; loading: boolean }

export default function RankingTable({ data, loading }: Props) {
  const navigate = useNavigate();

  const columns = [
    { title: '排名', dataIndex: 'rank', key: 'rank', width: 60, sorter: (a: OrgResult, b: OrgResult) => a.rank - b.rank },
    { title: '机构', dataIndex: 'org_id', key: 'org_id', render: (id: string) => <a onClick={() => navigate(`/orgs/${id}`)}>{id}</a> },
    { title: '满意度', dataIndex: 'satisfaction_score', key: 'satisfaction', render: (v: number) => v.toFixed(1) },
    { title: '上传全面性', dataIndex: 'upload_completeness_score', key: 'completeness', render: (v: number) => v.toFixed(1) },
    { title: '核心质量', dataIndex: 'core_quality_score', key: 'quality', render: (v: number) => v.toFixed(1) },
    { title: '糖化达标', dataIndex: 'hba1c_control_score', key: 'hba1c', render: (v: number) => v.toFixed(1) },
    { title: '及时率', dataIndex: 'timeliness_score', key: 'timeliness', render: (v: number) => v.toFixed(1) },
    { title: '附加分', dataIndex: 'additional_score', key: 'additional', render: (v: number) => v.toFixed(1) },
    {
      title: '最终得分', dataIndex: 'final_score', key: 'final_score',
      sorter: (a: OrgResult, b: OrgResult) => a.final_score - b.final_score,
      render: (v: number) => <strong style={{ color: v < 50 ? '#cf1322' : v < 70 ? '#faad14' : '#52c41a' }}>{v.toFixed(1)}</strong>,
    },
    {
      title: '风险', dataIndex: 'risk_level', key: 'risk', width: 80,
      render: (r: string) => {
        const colors: Record<string, string> = { low: 'green', medium: 'orange', high: 'red', critical: 'red' };
        const labels: Record<string, string> = { low: '低', medium: '中', high: '高', critical: '严重' };
        return <Tag color={colors[r]}>{labels[r]}</Tag>;
      },
    },
  ];

  return <Table dataSource={data} columns={columns} rowKey="org_id" loading={loading} pagination={false} scroll={{ x: 1200 }} />;
}
```

- [ ] **Step 2: Create IndicatorPage.tsx**

```tsx
import { Typography, Space, Button } from 'antd';
import { useIndicators, useCalculateIndicators } from '../hooks/useApi';
import RankingTable from '../components/indicators/RankingTable';

const { Title } = Typography;

export default function IndicatorPage() {
  const { data, isLoading, refetch } = useIndicators(1);
  const calculateMutation = useCalculateIndicators();

  const handleCalculate = async () => {
    await calculateMutation.mutateAsync(1);
    refetch();
  };

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Title level={3} style={{ margin: 0 }}>指标测算</Title>
        <Button type="primary" onClick={handleCalculate} loading={calculateMutation.isPending}>
          重新计算
        </Button>
      </Space>
      {data?.city_summary && (
        <p>全市均值: {data.city_summary.avg_score?.toFixed(1)} 分 | 中位数: {data.city_summary.median_score?.toFixed(1)} 分 | 机构数: {data.city_summary.total_orgs}</p>
      )}
      <RankingTable data={data?.org_results || []} loading={isLoading} />
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/indicators/ frontend/src/pages/IndicatorPage.tsx
git commit -m "feat: add indicator ranking page with sortable table"
```

---

### Task 13: 机构画像页面

**Files:**
- Create: `frontend/src/components/org/IndicatorRadarChart.tsx`
- Create: `frontend/src/components/org/OrgInfoCard.tsx`
- Modify: `frontend/src/pages/OrgProfilePage.tsx`

- [ ] **Step 1: Create IndicatorRadarChart.tsx**

```tsx
import ReactECharts from 'echarts-for-react';

interface Props {
  scores: { name: string; value: number }[];
  orgName: string;
}

export default function IndicatorRadarChart({ scores, orgName }: Props) {
  const option = {
    title: { text: `${orgName} 指标雷达图`, left: 'center' },
    tooltip: {},
    radar: {
      indicator: scores.map(s => ({ name: s.name, max: 100 })),
      center: ['50%', '55%'],
    },
    series: [{
      type: 'radar',
      data: [{ value: scores.map(s => s.value), name: orgName }],
      areaStyle: { opacity: 0.3 },
    }],
  };
  return <ReactECharts option={option} style={{ height: 400 }} />;
}
```

- [ ] **Step 2: Create OrgProfilePage.tsx**

```tsx
import { useParams } from 'react-router-dom';
import { Typography, Descriptions, Card, Row, Col, List, Tag } from 'antd';
import { useOrgProfile } from '../hooks/useApi';
import IndicatorRadarChart from '../components/org/IndicatorRadarChart';

const { Title } = Typography;

export default function OrgProfilePage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading } = useOrgProfile(id!, 1);

  if (isLoading || !data) return <div>加载中...</div>;

  const radarData = [
    { name: '满意度', value: data.scores?.satisfaction_score || 0 },
    { name: '上传全面性', value: data.scores?.upload_completeness_score || 0 },
    { name: '核心质量', value: data.scores?.core_quality_score || 0 },
    { name: '糖化达标', value: data.scores?.hba1c_control_score || 0 },
    { name: '及时率', value: data.scores?.timeliness_score || 0 },
  ];

  return (
    <div>
      <Title level={3}>{id} - 机构画像</Title>
      <Row gutter={16}>
        <Col span={12}>
          <Card title="基本信息">
            <Descriptions column={1} size="small">
              <Descriptions.Item label="签约患者数">{data.basic_info?.patient_count}</Descriptions.Item>
              <Descriptions.Item label="老年患者占比">{((data.basic_info?.elderly_ratio || 0) * 100).toFixed(1)}%</Descriptions.Item>
              <Descriptions.Item label="复杂病情占比">{((data.basic_info?.complex_ratio || 0) * 100).toFixed(1)}%</Descriptions.Item>
              <Descriptions.Item label="最终得分"><strong>{data.scores?.final_score?.toFixed(1)}</strong></Descriptions.Item>
              <Descriptions.Item label="排名">{data.scores?.rank}</Descriptions.Item>
              <Descriptions.Item label="风险等级">
                <Tag color={data.scores?.risk_level === 'critical' ? 'red' : 'orange'}>{data.scores?.risk_level}</Tag>
              </Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
        <Col span={12}>
          <IndicatorRadarChart scores={radarData} orgName={id!} />
        </Col>
      </Row>
      {data.qc_issues && data.qc_issues.length > 0 && (
        <Card title="数据异常清单" style={{ marginTop: 16 }}>
          <List
            dataSource={data.qc_issues}
            renderItem={(item: any) => (
              <List.Item>
                <Tag color="red">{item.severity}</Tag>
                [{item.table_name}] {item.field_name}: {item.issue_detail}
              </List.Item>
            )}
          />
        </Card>
      )}
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/pages/OrgProfilePage.tsx frontend/src/components/org/
git commit -m "feat: add org profile page with radar chart and QC issues"
```

---

## Phase 4: Agent + 报告（Day 7-8）

### Task 14: Agent 解释服务（后端）

**Files:**
- Create: `backend/app/services/agent_service.py`
- Create: `backend/app/routers/agent.py`
- Modify: `backend/app/main.py` — register agent router

- [ ] **Step 1: Create agent_service.py**

```python
import re
from sqlalchemy.orm import Session
from app.models.system_tables import IndicatorResult, OrgAssessmentResult, QCResult

class AgentService:
    """Pre-generated Agent: rule-driven query + template filling."""

    TEMPLATES = {
        "why_low_score": {
            "pattern": r"为什么|扣分|得分.*低",
            "handler": "_explain_low_score",
        },
        "risk_orgs": {
            "pattern": r"哪些.*风险|风险机构|异常机构",
            "handler": "_list_risk_orgs",
        },
        "what_if": {
            "pattern": r"如果.*提升|如果.*改善|模拟",
            "handler": "_simulate_improvement",
        },
        "generate_report": {
            "pattern": r"生成.*报告|考核报告|报告",
            "handler": "_trigger_report",
        },
    }

    def __init__(self, db: Session):
        self.db = db

    def handle(self, session_id: int, question: str, org_id: str | None = None) -> dict:
        for name, tpl in self.TEMPLATES.items():
            if re.search(tpl["pattern"], question):
                handler = getattr(self, tpl["handler"])
                return handler(session_id, question, org_id)
        return {"answer": "抱歉，我暂时无法理解这个问题。您可以尝试问：\n- 为什么某机构得分较低？\n- 哪些机构存在风险？\n- 生成考核报告", "supporting_data": {}, "related_orgs": []}

    def _explain_low_score(self, session_id: int, question: str, org_id: str | None) -> dict:
        if not org_id:
            # Try to extract org_id from question
            match = re.search(r'(ORG_[A-C])', question)
            org_id = match.group(1) if match else None

        if not org_id:
            return {"answer": "请指定要分析的机构（如 ORG_A）", "supporting_data": {}, "related_orgs": []}

        result = self.db.query(OrgAssessmentResult).filter_by(
            upload_session_id=session_id, org_id=org_id).first()
        if not result:
            return {"answer": f"未找到机构 {org_id} 的考核数据。", "supporting_data": {}, "related_orgs": []}

        # Get indicator details
        indicators = self.db.query(IndicatorResult).filter_by(
            upload_session_id=session_id, org_id=org_id).all()
        indicator_map = {i.indicator_code: i for i in indicators}

        # Build deduction analysis
        deductions = []
        scores = {
            "I01": ("短期签约服务时长占比", result.timeliness_score if result.timeliness_score else 0),
            "I02": ("数据上传全面性", result.upload_completeness_score),
            "I03": ("核心数据上传质量", result.core_quality_score),
            "I04": ("糖化血红蛋白达标率", result.hba1c_control_score),
        }

        for code, (name, score) in scores.items():
            ind = indicator_map.get(code)
            if ind and score < 15:  # less than full marks
                deductions.append(f"- **{name}**：得分 {score:.1f}，{ind.deduction_reason or '未达全市平均水平'}")

        improvements = [
            "1. 提升健康管理数据上传完整率至全市中位数以上",
            "2. 加强对老年患者和复杂病情患者的糖化血红蛋白管理",
            "3. 确保业务发生后 31 天内完成数据上传",
            "4. 核实检验数据与医保申报数据的一致性",
        ]

        answer = f"""## {org_id} 考核得分分析

**最终得分：{result.final_score:.1f} 分 | 排名：第 {result.rank} 名 | 风险等级：{result.risk_level}**

### 得分构成
| 指标 | 得分 |
|------|------|
| 满意度 | {result.satisfaction_score:.1f} |
| 上传全面性 | {result.upload_completeness_score:.1f} |
| 核心质量 | {result.core_quality_score:.1f} |
| 糖化达标 | {result.hba1c_control_score:.1f} |
| 及时率 | {result.timeliness_score:.1f} |
| 附加分 | {result.additional_score:.1f} |

### 主要扣分项
{chr(10).join(deductions) if deductions else '各项指标表现良好'}

### 整改建议
{chr(10).join(improvements)}
"""

        return {"answer": answer, "supporting_data": {"org_id": org_id, "final_score": result.final_score}, "related_orgs": [org_id]}

    def _list_risk_orgs(self, session_id: int, question: str, org_id: str | None) -> dict:
        risk_orgs = self.db.query(OrgAssessmentResult).filter(
            OrgAssessmentResult.upload_session_id == session_id,
            OrgAssessmentResult.risk_level.in_(["high", "critical"]),
        ).order_by(OrgAssessmentResult.final_score).all()

        if not risk_orgs:
            return {"answer": "当前没有高风险机构。", "supporting_data": {}, "related_orgs": []}

        rows = []
        for org in risk_orgs:
            rows.append(f"| {org.org_id} | {org.final_score:.1f} | {org.risk_level} | {org.settlement_suggestion} |")

        answer = f"""## 风险机构清单

| 机构 | 得分 | 风险等级 | 兑现建议 |
|------|------|----------|----------|
{chr(10).join(rows)}

### 主要风险类型
- **数据质量异常**：存在检验值超合理范围、上传不及时等问题
- **差值占比过高**：健康管理数据与医保申报数据不一致
- **得分低于 50 分**：存在协议处理风险

### 建议措施
- 立即核实数据质量和上传流程
- 关注差值占比 > 50% 的机构，暂停结余兑现
- 对得分 < 50 分的机构启动协议处理程序
"""
        return {"answer": answer, "supporting_data": {"count": len(risk_orgs)}, "related_orgs": [o.org_id for o in risk_orgs]}

    def _simulate_improvement(self, session_id: int, question: str, org_id: str | None) -> dict:
        return {"answer": """## What-If 模拟分析

此功能将在后续版本中支持精确的指标模拟计算。

目前您可以在指标测算页面查看各机构当前得分，手动估算改善后的影响。
""", "supporting_data": {}, "related_orgs": []}

    def _trigger_report(self, session_id: int, question: str, org_id: str | None) -> dict:
        return {"answer": "正在生成考核报告，请前往"考核报告"页面查看。", "supporting_data": {"action": "navigate_to_reports"}, "related_orgs": []}
```

- [ ] **Step 2: Create routers/agent.py**

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app.services.agent_service import AgentService

router = APIRouter(prefix="/api/agent", tags=["agent"])

class AskRequest(BaseModel):
    session_id: int
    question: str
    org_id: str | None = None

@router.post("/ask")
def ask(req: AskRequest, db: Session = Depends(get_db)):
    agent = AgentService(db)
    return agent.handle(req.session_id, req.question, req.org_id)
```

- [ ] **Step 3: Register in main.py — add `app.include_router(agent.router)`**

- [ ] **Step 4: Test with curl**

```bash
curl -X POST http://localhost:8000/api/agent/ask \
  -H "Content-Type: application/json" \
  -d '{"session_id": 1, "question": "为什么 ORG_C 得分低？", "org_id": "ORG_C"}'
```

Expected: Markdown answer explaining ORG_C's low score.

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/agent_service.py backend/app/routers/agent.py
git commit -m "feat: add Agent explanation service with template-based Q&A"
```

---

### Task 15: Agent 对话页面（前端）

**Files:**
- Create: `frontend/src/components/agent/ChatMessageList.tsx`
- Create: `frontend/src/components/agent/QuickQuestionChips.tsx`
- Modify: `frontend/src/pages/AgentChatPage.tsx`

- [ ] **Step 1: Create ChatMessageList.tsx**

```tsx
import ReactMarkdown from 'react-markdown';
import { RobotOutlined, UserOutlined } from '@ant-design/icons';

interface Message { role: 'user' | 'agent'; content: string }

interface Props { messages: Message[] }

export default function ChatMessageList({ messages }: Props) {
  return (
    <div style={{ maxHeight: 500, overflow: 'auto', padding: 16 }}>
      {messages.map((msg, i) => (
        <div key={i} style={{ marginBottom: 16, display: 'flex', gap: 12, alignItems: 'flex-start' }}>
          <span style={{ fontSize: 20, marginTop: 4 }}>
            {msg.role === 'agent' ? <RobotOutlined style={{ color: '#1677ff' }} /> : <UserOutlined />}
          </span>
          <div style={{
            flex: 1, padding: '12px 16px', borderRadius: 8,
            background: msg.role === 'agent' ? '#f0f5ff' : '#f5f5f5',
          }}>
            {msg.role === 'agent' ? <ReactMarkdown>{msg.content}</ReactMarkdown> : <p style={{ margin: 0 }}>{msg.content}</p>}
          </div>
        </div>
      ))}
    </div>
  );
}
```

- [ ] **Step 2: Create QuickQuestionChips.tsx**

```tsx
import { Space, Tag } from 'antd';

const QUICK_QUESTIONS = [
  { label: '📊 生成考核报告', question: '生成本年度考核评价报告' },
  { label: '⚠️ 风险机构', question: '哪些机构存在数据上传质量风险？' },
  { label: '📋 扣分分析', question: '为什么 ORG_C 得分较低？' },
  { label: '🔮 What-If', question: '如果 ORG_C 将及时率提升到全市均值，最终得分能提升多少？' },
];

interface Props { onSelect: (q: string) => void }

export default function QuickQuestionChips({ onSelect }: Props) {
  return (
    <Space wrap style={{ padding: '12px 16px' }}>
      {QUICK_QUESTIONS.map(q => (
        <Tag key={q.label} style={{ cursor: 'pointer', padding: '4px 12px', fontSize: 14 }}
          color="blue" onClick={() => onSelect(q.question)}>
          {q.label}
        </Tag>
      ))}
    </Space>
  );
}
```

- [ ] **Step 3: Create AgentChatPage.tsx**

```tsx
import { useState } from 'react';
import { Typography, Input, Button, Space } from 'antd';
import { SendOutlined } from '@ant-design/icons';
import ChatMessageList from '../components/agent/ChatMessageList';
import QuickQuestionChips from '../components/agent/QuickQuestionChips';
import { askAgent } from '../api';

const { Title } = Typography;

export default function AgentChatPage() {
  const [messages, setMessages] = useState<{ role: 'user' | 'agent'; content: string }[]>([
    { role: 'agent', content: '你好！我是糖策 Agent。我可以帮你分析机构考核得分、识别风险机构、生成考核报告。请选择一个快捷问题或输入你的问题。' },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const sendMessage = async (question: string) => {
    const q = question.trim();
    if (!q) return;
    setMessages(prev => [...prev, { role: 'user', content: q }]);
    setInput('');
    setLoading(true);
    try {
      // Try to extract org_id from question
      const orgMatch = q.match(/ORG_[A-C]/);
      const result = await askAgent(1, q, orgMatch?.[0]);
      setMessages(prev => [...prev, { role: 'agent', content: result.answer }]);
    } catch {
      setMessages(prev => [...prev, { role: 'agent', content: '抱歉，处理请求时出错。请重试。' }]);
    }
    setLoading(false);
  };

  return (
    <div>
      <Title level={3}>Agent 对话</Title>
      <QuickQuestionChips onSelect={sendMessage} />
      <ChatMessageList messages={messages} />
      <div style={{ display: 'flex', gap: 8, marginTop: 16 }}>
        <Input.TextArea
          value={input} onChange={e => setInput(e.target.value)}
          placeholder="输入问题，如：为什么 ORG_C 得分较低？"
          onPressEnter={(e) => { if (!e.shiftKey) { e.preventDefault(); sendMessage(input); }}}
          rows={2} disabled={loading}
        />
        <Button type="primary" icon={<SendOutlined />} onClick={() => sendMessage(input)} loading={loading}>
          发送
        </Button>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/agent/ frontend/src/pages/AgentChatPage.tsx
git commit -m "feat: add Agent chat page with quick questions and markdown rendering"
```

---

### Task 16: 报告生成服务（后端）

**Files:**
- Create: `backend/app/services/report_service.py`
- Create: `backend/app/routers/reports.py`
- Modify: `backend/app/main.py` — register reports router

- [ ] **Step 1: Create report_service.py**

```python
from sqlalchemy.orm import Session
from app.models.system_tables import OrgAssessmentResult, IndicatorResult, QCResult

class ReportService:
    def __init__(self, db: Session):
        self.db = db

    def generate(self, session_id: int, report_type: str, org_id: str | None = None) -> str:
        if report_type == "gov":
            return self._generate_gov_report(session_id)
        elif report_type == "org" and org_id:
            return self._generate_org_report(session_id, org_id)
        return "Unknown report type"

    def _generate_gov_report(self, session_id: int) -> str:
        results = self.db.query(OrgAssessmentResult).filter_by(
            upload_session_id=session_id).order_by(OrgAssessmentResult.rank).all()

        if not results:
            return "暂无考核数据，请先上传数据并完成指标计算。"

        avg_score = sum(r.final_score for r in results) / len(results)
        risk_count = sum(1 for r in results if r.risk_level in ("high", "critical"))
        full_settle = sum(1 for r in results if r.settlement_suggestion == "full")
        partial_settle = sum(1 for r in results if r.settlement_suggestion == "partial")
        protocol_risk = sum(1 for r in results if r.settlement_suggestion == "protocol_risk")

        rows = []
        for r in results:
            rows.append(f"| {r.rank} | {r.org_id} | {r.final_score:.1f} | {r.risk_level} | {r.settlement_suggestion} |")

        qc_count = self.db.query(QCResult).filter_by(upload_session_id=session_id).count()

        return f"""# 糖尿病门特按人头总额付费考核评价报告（医保部门版）

## 一、总体情况

- **考核机构数：** {len(results)} 家
- **平均得分：** {avg_score:.1f} 分
- **风险机构数：** {risk_count} 家
- **数据异常总数：** {qc_count} 条
- **全量兑现机构：** {full_settle} 家
- **部分兑现机构：** {partial_settle} 家
- **协议处理风险：** {protocol_risk} 家

## 二、机构排名

| 排名 | 机构 | 最终得分 | 风险等级 | 结余兑现建议 |
|------|------|----------|----------|-------------|
{chr(10).join(rows)}

## 三、结余资金兑现建议

1. 得分 ≥ 85 分且无数据异常 → **全量兑现**
2. 得分 70-85 分或存在数据异常 → **部分兑现**，暂扣 20% 结余资金
3. 得分 50-70 分 → **暂缓兑现**，限期整改
4. 得分 < 50 分 → **协议处理风险**，建议启动协议处理程序

## 四、整改建议

- 要求各机构在一个月内完成数据质量整改
- 重点关注差值占比 > 50% 的机构
- 加强短期签约和服务时长的监管
- 督促糖化血红蛋白达标率低的机构加强患者管理
"""
        return report

    def _generate_org_report(self, session_id: int, org_id: str) -> str:
        result = self.db.query(OrgAssessmentResult).filter_by(
            upload_session_id=session_id, org_id=org_id).first()
        if not result:
            return f"未找到机构 {org_id} 的考核数据。"

        return f"""# {org_id} 考核整改报告（机构版）

## 一、考核结果

- **最终得分：** {result.final_score:.1f} 分
- **排名：** 第 {result.rank} 名
- **风险等级：** {result.risk_level}
- **结余兑现建议：** {result.settlement_suggestion}

## 二、得分明细

| 指标 | 得分 |
|------|------|
| 满意度指标 | {result.satisfaction_score:.1f} |
| 上传全面性 | {result.upload_completeness_score:.1f} |
| 核心质量 | {result.core_quality_score:.1f} |
| 糖化达标 | {result.hba1c_control_score:.1f} |
| 及时率 | {result.timeliness_score:.1f} |
| 附加分 | {result.additional_score:.1f} |

## 三、整改建议

1. 核实健康管理数据上传完整性和及时性
2. 检查三项核心检验数据质量（糖化血红蛋白、肌酐、低密度脂蛋白）
3. 确保业务发生后 31 天内完成数据上传
4. 核对健康管理数据与医保申报数据的一致性

## 四、下期目标

力争下期得分提升至 85 分以上，达到全量兑现标准。
"""
```

- [ ] **Step 2: Create routers/reports.py**

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app.services.report_service import ReportService

router = APIRouter(prefix="/api/reports", tags=["reports"])

class GenerateRequest(BaseModel):
    session_id: int
    report_type: str  # "gov" or "org"
    org_id: str | None = None

@router.post("/generate")
def generate_report(req: GenerateRequest, db: Session = Depends(get_db)):
    service = ReportService(db)
    content = service.generate(req.session_id, req.report_type, req.org_id)
    return {"content": content, "report_type": req.report_type}
```

- [ ] **Step 3: Register in main.py**

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/report_service.py backend/app/routers/reports.py
git commit -m "feat: add report generation service (gov + org editions)"
```

---

### Task 17: 报告预览页面（前端）

**Files:**
- Create: `frontend/src/components/report/ReportPreview.tsx`
- Modify: `frontend/src/pages/ReportPage.tsx`

- [ ] **Step 1: Create ReportPage.tsx**

```tsx
import { useState } from 'react';
import { Typography, Radio, Button, Space, Spin } from 'antd';
import ReactMarkdown from 'react-markdown';
import { generateReport } from '../api';

const { Title } = Typography;

export default function ReportPage() {
  const [type, setType] = useState<'gov' | 'org'>('gov');
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(false);

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const result = await generateReport(1, type);
      setContent(result.content);
    } catch {
      setContent('报告生成失败，请重试。');
    }
    setLoading(false);
  };

  return (
    <div>
      <Title level={3}>考核报告</Title>
      <Space style={{ marginBottom: 16 }}>
        <Radio.Group value={type} onChange={e => setType(e.target.value)}>
          <Radio.Button value="gov">医保部门版</Radio.Button>
          <Radio.Button value="org">机构整改版</Radio.Button>
        </Radio.Group>
        <Button type="primary" onClick={handleGenerate} loading={loading}>
          生成报告
        </Button>
      </Space>
      {loading ? <Spin /> : (
        <div style={{ background: '#fff', padding: 24, borderRadius: 8, border: '1px solid #f0f0f0', maxWidth: 900 }}>
          {content ? <ReactMarkdown>{content}</ReactMarkdown> : <p style={{ color: '#999' }}>点击"生成报告"按钮生成考核报告</p>}
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/pages/ReportPage.tsx
git commit -m "feat: add report preview page with gov/org edition toggle"
```

---

## Phase 5: 收尾优化（Day 9）

### Task 18: 后端路由注册与联调

**Files:**
- Modify: `backend/app/main.py` — ensure all routers registered
- Create: `backend/app/routers/indicators.py`
- Create: `backend/app/routers/orgs.py`
- Create: `backend/app/routers/dashboard.py`

- [ ] **Step 1: Create indicators router**

```python
# backend/app/routers/indicators.py
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app.services.indicator_engine import IndicatorEngine
from app.services.scoring_engine import run_scoring
from app.models.system_tables import OrgAssessmentResult, IndicatorResult

router = APIRouter(prefix="/api/indicators", tags=["indicators"])

class CalculateRequest(BaseModel):
    session_id: int

@router.post("/calculate")
def calculate(req: CalculateRequest, db: Session = Depends(get_db)):
    engine = IndicatorEngine(db)
    engine.calculate_all(req.session_id)
    run_scoring(db, req.session_id)
    return {"status": "ok", "message": "指标计算和评分完成"}

@router.get("/{session_id}")
def get_indicators(session_id: int, org_id: str | None = Query(None), db: Session = Depends(get_db)):
    org_results = db.query(OrgAssessmentResult).filter_by(upload_session_id=session_id)
    if org_id:
        org_results = org_results.filter_by(org_id=org_id)
    org_results = org_results.order_by(OrgAssessmentResult.rank).all()

    indicator_details = db.query(IndicatorResult).filter_by(upload_session_id=session_id)
    if org_id:
        indicator_details = indicator_details.filter_by(org_id=org_id)
    indicator_details = indicator_details.all()

    scores = [r.final_score for r in org_results]
    avg_score = sum(scores) / len(scores) if scores else 0
    median_score = sorted(scores)[len(scores)//2] if scores else 0

    return {
        "city_summary": {"avg_score": round(avg_score, 2), "median_score": round(median_score, 2), "total_orgs": len(org_results)},
        "org_results": [{c.name: getattr(r, c.name) for c in r.__table__.columns} for r in org_results],
        "indicator_details": [{c.name: getattr(d, c.name) for c in d.__table__.columns} for d in indicator_details],
    }
```

- [ ] **Step 2: Create orgs router**

```python
# backend/app/routers/orgs.py
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.system_tables import OrgAssessmentResult, IndicatorResult, QCResult
from app.models.input_tables import PatientProfile

router = APIRouter(prefix="/api/orgs", tags=["orgs"])

@router.get("/{org_id}")
def get_org_profile(org_id: str, session_id: int = Query(...), db: Session = Depends(get_db)):
    result = db.query(OrgAssessmentResult).filter_by(
        upload_session_id=session_id, org_id=org_id).first()

    patients = db.query(PatientProfile).filter_by(
        upload_session_id=session_id, org_id=org_id).all()
    n = len(patients) if patients else 1
    elderly_ratio = sum(1 for p in patients if p.is_elderly) / n
    complex_ratio = sum(1 for p in patients if p.complex_disease_count >= 2) / n

    qc_issues = db.query(QCResult).filter_by(upload_session_id=session_id).all()
    # Filter QC issues related to this org (by patient in patient_profile)
    org_patient_ids = {p.patient_id for p in patients}
    org_qc = [q for q in qc_issues if q.record_id in org_patient_ids]

    scores = {}
    if result:
        scores = {c.name: getattr(result, c.name) for c in result.__table__.columns}

    return {
        "basic_info": {"org_id": org_id, "patient_count": len(patients), "elderly_ratio": round(elderly_ratio, 4), "complex_ratio": round(complex_ratio, 4)},
        "scores": scores,
        "qc_issues": [{c.name: getattr(q, c.name) for c in q.__table__.columns} for q in org_qc],
    }
```

- [ ] **Step 3: Create dashboard router**

```python
# backend/app/routers/dashboard.py
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.system_tables import OrgAssessmentResult, QCResult
from app.models.input_tables import PatientProfile

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

@router.get("")
def get_dashboard(session_id: int = Query(...), db: Session = Depends(get_db)):
    results = db.query(OrgAssessmentResult).filter_by(
        upload_session_id=session_id).order_by(OrgAssessmentResult.rank).all()

    total_patients = db.query(PatientProfile).filter_by(upload_session_id=session_id).count()
    qc_count = db.query(QCResult).filter_by(upload_session_id=session_id).count()

    avg_score = sum(r.final_score for r in results) / len(results) if results else 0
    risk_count = sum(1 for r in results if r.risk_level in ("high", "critical"))

    settlement = {"full": 0, "partial": 0, "hold": 0}
    for r in results:
        if r.settlement_suggestion in settlement:
            settlement[r.settlement_suggestion] += 1

    return {
        "total_orgs": len(results),
        "total_patients": total_patients,
        "avg_score": round(avg_score, 2),
        "risk_org_count": risk_count,
        "qc_issue_count": qc_count,
        "settlement_summary": settlement,
        "top5_orgs": [serialize(r) for r in results[:5]],
        "bottom5_orgs": [serialize(r) for r in results[-5:]],
    }

def serialize(obj):
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}
```

- [ ] **Step 4: Update main.py — register all routers**

```python
from app.routers import upload, indicators, orgs, agent, reports, dashboard

app.include_router(upload.router)
app.include_router(indicators.router)
app.include_router(orgs.router)
app.include_router(agent.router)
app.include_router(reports.router)
app.include_router(dashboard.router)
```

- [ ] **Step 5: End-to-end smoke test**

```bash
# Terminal 1: Backend
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend && npm run dev

# Test full flow:
# 1. Open http://localhost:5173 → Dashboard loads with data
# 2. Navigate to /upload → upload sample CSVs
# 3. Navigate to /indicators → see ranking table
# 4. Click an org → see profile with radar chart
# 5. Navigate to /agent → ask "哪些机构有风险？"
# 6. Navigate to /reports → generate report
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/routers/ backend/app/main.py
git commit -m "feat: add remaining routers and complete E2E integration"
```

---

### Task 19: 演示准备

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README.md**

```markdown
# 糖策 Agent

糖尿病门特按人头总额付费考核与结算智能体 — 模法学院 S4 医保智能体开发专场

## 快速启动

### 后端
\`\`\`bash
cd backend
pip install -r requirements.txt
python sample_data/load_sample_data.py
uvicorn app.main:app --reload --port 8000
\`\`\`

### 前端
\`\`\`bash
cd frontend
npm install
npm run dev
\`\`\`

### 访问
打开 http://localhost:5173

## 演示步骤

1. **驾驶舱** → 查看总体统计
2. **数据导入** → 上传 sample_data/ 下 6 个 CSV 文件
3. **质控结果** → 查看数据异常标记
4. **指标测算** → 点击"重新计算"，查看排名表
5. **Agent 对话** → 点击快捷问题或输入问题
6. **考核报告** → 生成医保版/机构版报告
```

- [ ] **Step 2: E2E verification against spec §12**

| # | 验收标准 | 验证方法 |
|---|---------|---------|
| 1 | 上传脱敏数据 → 完成字段识别和校验 | 上传 6 个 CSV，检查 detected_tables 返回 |
| 2 | 数据校验完成 → 输出指标得分 | 调用 /api/indicators/calculate → 查询 /api/indicators/1 |
| 3 | 异常数据 → 风险提示 | 检查 /api/qc/1 返回的 issues |
| 4 | 选择机构 → Agent 解释扣分原因 | POST /api/agent/ask with org_id |
| 5 | 生成报告 → 结构化考核报告 | POST /api/reports/generate |
| 6 | 得分 < 50 → 协议处理风险 | 检查 ORG_C 的 settlement_suggestion |

- [ ] **Step 3: Record demo video** following the 8-step script in spec §11

- [ ] **Step 4: Commit final version**

```bash
git add README.md
git commit -m "docs: add README with quickstart and demo script"
```

---

## Verification Checklist

After all tasks complete, verify end-to-end:

1. `cd backend && uvicorn app.main:app --port 8000` — no import errors, health check returns `{"status":"ok"}`
2. `python sample_data/load_sample_data.py` — loads all 6 tables
3. `curl -X POST http://localhost:8000/api/upload -F "files=@sample_data/patient_profile.csv"` — returns detected tables
4. `curl -X POST http://localhost:8000/api/indicators/calculate -H "Content-Type: application/json" -d '{"session_id":1}'` — returns `{"status":"ok"}`
5. `curl http://localhost:8000/api/indicators/1` — returns org results with scores
6. `curl http://localhost:8000/api/dashboard?session_id=1` — returns dashboard data
7. `curl -X POST http://localhost:8000/api/agent/ask -H "Content-Type: application/json" -d '{"session_id":1,"question":"为什么 ORG_C 得分低？","org_id":"ORG_C"}'` — returns markdown explanation
8. `curl -X POST http://localhost:8000/api/reports/generate -H "Content-Type: application/json" -d '{"session_id":1,"report_type":"gov"}'` — returns report markdown
9. `cd frontend && npm run dev` — all 6 pages render, navigation works
10. Dashboard shows stat cards and chart
11. Upload page accepts CSV files
12. Indicator page shows ranking table
13. Org profile shows radar chart
14. Agent chat sends messages and receives answers
15. Report page generates and renders markdown
