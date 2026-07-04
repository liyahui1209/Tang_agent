"""LLM 客户端:DeepSeek 主 / Qwen 降级 / 模板 fallback"""
from __future__ import annotations
import os
import json
import httpx
from typing import AsyncIterator, Optional


# ===== 配置(从环境变量读取)=====
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

QWEN_API_KEY = os.getenv("QWEN_API_KEY", "")
QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
QWEN_MODEL = os.getenv("QWEN_MODEL", "qwen-turbo")

LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "30"))


def _provider_available(name: str) -> bool:
    return bool({
        "deepseek": DEEPSEEK_API_KEY,
        "qwen": QWEN_API_KEY,
    }.get(name, ""))


async def _stream_chat(messages: list[dict], provider: str = "deepseek") -> AsyncIterator[str]:
    """流式调用 OpenAI 兼容协议。provider 切换 base_url/key。"""
    cfg = {
        "deepseek": (DEEPSEEK_BASE_URL, DEEPSEEK_API_KEY, DEEPSEEK_MODEL),
        "qwen": (QWEN_BASE_URL, QWEN_API_KEY, QWEN_MODEL),
    }[provider]
    base_url, api_key, model = cfg
    if not api_key:
        return

    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "temperature": 0.3,
    }
    try:
        async with httpx.AsyncClient(timeout=LLM_TIMEOUT) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        obj = json.loads(data)
                        delta = obj["choices"][0].get("delta", {}).get("content")
                        if delta:
                            yield delta
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
    except Exception as e:
        # 抛错让上层切换 provider
        raise RuntimeError(f"{provider} stream failed: {e}") from e


async def stream_chat_with_fallback(
    messages: list[dict],
    prefer: str = "deepseek",
) -> AsyncIterator[str]:
    """依次尝试 prefer -> qwen -> 抛出空(由调用方降级到模板)"""
    order = [prefer, "qwen"] if prefer == "deepseek" else ["qwen", "deepseek"]
    last_err: Optional[Exception] = None
    for prov in order:
        if not _provider_available(prov):
            continue
        try:
            async for chunk in _stream_chat(messages, prov):
                yield chunk
            return  # 成功完成
        except Exception as e:
            last_err = e
            continue
    # 都没有可用 provider,抛错
    if last_err:
        raise last_err
    raise RuntimeError("no LLM provider configured (set DEEPSEEK_API_KEY or QWEN_API_KEY)")


def is_llm_configured() -> bool:
    return _provider_available("deepseek") or _provider_available("qwen")


def chat_completion_sync(messages: list[dict], prefer: str = "deepseek", timeout: float | None = None) -> str:
    """同步非流式调用 LLM，依次尝试 prefer -> qwen，失败返回空字符串。"""
    cfg_order = [prefer, "qwen"] if prefer == "deepseek" else ["qwen", "deepseek"]
    to = timeout or LLM_TIMEOUT
    for provider in cfg_order:
        cfg = {
            "deepseek": (DEEPSEEK_BASE_URL, DEEPSEEK_API_KEY, DEEPSEEK_MODEL),
            "qwen": (QWEN_BASE_URL, QWEN_API_KEY, QWEN_MODEL),
        }[provider]
        base_url, api_key, model = cfg
        if not api_key:
            continue
        url = f"{base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "temperature": 0.3,
        }
        try:
            with httpx.Client(timeout=to) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                obj = resp.json()
                content = obj["choices"][0].get("message", {}).get("content", "")
                return content.strip()
        except Exception:
            continue
    return ""
