"""環境設定:LLM 來源與遊戲參數,全部可由 .env / 環境變數覆寫。"""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


@dataclass
class Config:
    base_url: str = os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1")
    model: str = os.getenv("MODEL", "gemma3:27b")
    api_key: str = os.getenv("OPENAI_API_KEY", "ollama")
    llm_timeout: float = float(os.getenv("LLM_TIMEOUT", "30"))
    retries: int = int(os.getenv("REQUEST_RETRIES", "1"))
    all_ai: bool = _bool("ALL_AI", False)
    human_seat: int = int(os.getenv("HUMAN_SEAT", "0"))
    human_timeout: float = float(os.getenv("HUMAN_TIMEOUT", "90"))


config = Config()


# 開局可選的模型來源(前端用 key 選,後端解析成 base_url/model/api_key)
MODEL_PRESETS = {
    "deepseek-flash": {"label": "DeepSeek V4 Flash(雲端·快·便宜)",
                       "base_url": "https://api.deepseek.com",
                       "model": "deepseek-v4-flash", "key_env": "DEEPSEEK_API_KEY"},
    "deepseek-pro": {"label": "DeepSeek V4 Pro(雲端·最強·較貴)",
                     "base_url": "https://api.deepseek.com",
                     "model": "deepseek-v4-pro", "key_env": "DEEPSEEK_API_KEY"},
    "local-gemma3": {"label": "本機 gemma3:27b(實驗室 5090)",
                     "base_url": "http://localhost:11434/v1",
                     "model": "gemma3:27b", "key_env": None},
}


def resolve_preset(key: str) -> dict | None:
    """把前端的 model preset key 解析成實際連線參數;未知 key 回 None。"""
    p = MODEL_PRESETS.get(key)
    if not p:
        return None
    if p["key_env"]:
        # 優先用專屬 env;否則退回 .env 的 OPENAI_API_KEY(目前 DeepSeek key 放這)
        api_key = os.getenv(p["key_env"]) or config.api_key or "x"
    else:
        api_key = "ollama"
    return {"base_url": p["base_url"], "model": p["model"], "api_key": api_key}
