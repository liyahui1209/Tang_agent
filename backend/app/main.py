from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import config
from app.database import init_db
from app.routers import upload, qc, indicators, dashboard, orgs, reports, agent, preprocessing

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


app.include_router(upload.router)
app.include_router(qc.router)
app.include_router(indicators.router)
app.include_router(dashboard.router)
app.include_router(orgs.router)
app.include_router(reports.router)
app.include_router(agent.router)
app.include_router(preprocessing.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}