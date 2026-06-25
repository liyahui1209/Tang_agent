import os
from pathlib import Path

from dotenv import load_dotenv

# 项目级 .env 加载(backend/.env),不污染用户环境变量
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_BACKEND_ROOT / ".env")


BACKEND_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = BACKEND_ROOT / "tangce_agent.db"
DEFAULT_UPLOAD = BACKEND_ROOT / "uploads"


class Config:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{DEFAULT_DB.as_posix()}"
    )
    # PostgreSQL 切换:export DATABASE_URL=postgresql://user:pass@localhost/tangce
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", str(DEFAULT_UPLOAD))
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000", "http://localhost:5174"]
    # LLM 配置(可选,未配置时 Agent 走模板降级)
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    QWEN_API_KEY: str = os.getenv("QWEN_API_KEY", "")


config = Config()
