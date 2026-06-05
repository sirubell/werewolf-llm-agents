"""OpenAI 相容 LLM 呼叫,含 timeout、重試、簡轉繁。來源(base_url/model/key)可在開局時切換。"""
from __future__ import annotations

import asyncio
import sys

from openai import AsyncOpenAI

from .config import config

# 簡體 → 繁體(台灣用語)。DeepSeek 等模型常輸出簡體,統一轉繁體給台灣評審看。
try:
    from opencc import OpenCC
    _cc: "OpenCC | None" = OpenCC("s2twp")
except Exception:  # noqa: BLE001
    _cc = None


def _is_ollama(base_url: str) -> bool:
    return any(h in base_url for h in ("localhost", "127.0.0.1", "11434"))


# 目前生效的來源(可由 set_provider 動態替換,demo 單局序列執行,用模組級狀態即可)
_state: dict = {
    "client": AsyncOpenAI(base_url=config.base_url, api_key=config.api_key),
    "model": config.model,
    # keep_alive 是 Ollama 專屬參數,遠端 API 不認得 → 只有本機才送
    "extra": {"keep_alive": "30m"} if _is_ollama(config.base_url) else {},
}


def set_provider(base_url: str, model: str, api_key: str | None) -> None:
    """開局時切換 LLM 來源。"""
    _state["client"] = AsyncOpenAI(base_url=base_url, api_key=api_key or "x")
    _state["model"] = model
    _state["extra"] = {"keep_alive": "30m"} if _is_ollama(base_url) else {}


def current_model() -> str:
    return _state["model"]


async def chat(messages: list[dict], temperature: float = 0.7, max_tokens: int = 512,
               response_format: dict | None = None) -> str:
    """回傳模型文字(已轉繁體)。全部嘗試失敗則 raise(由 agent 層接住並 fallback)。

    max_tokens 給較大餘裕:reasoning 模型會先吃 token 思考,太小會被截斷成空字串;
    content 為空時退而取 reasoning 欄位。
    response_format:可傳 {"type": "json_object"} 啟用 JSON mode(強制只輸出 JSON)。
    """
    last_err: Exception | None = None
    for _ in range(config.retries + 1):
        try:
            kwargs = dict(
                model=_state["model"],
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                extra_body=_state["extra"],
            )
            if response_format is not None:
                kwargs["response_format"] = response_format
            resp = await asyncio.wait_for(
                _state["client"].chat.completions.create(**kwargs),
                timeout=config.llm_timeout,
            )
            msg = resp.choices[0].message
            content = (msg.content or "").strip()
            if not content:  # 思考模型可能把內容放在 reasoning 欄位
                content = (getattr(msg, "reasoning", None)
                           or getattr(msg, "reasoning_content", None) or "").strip()
            if _cc and content:
                content = _cc.convert(content)  # 統一轉繁體
            return content
        except Exception as e:  # noqa: BLE001 - demo 要韌性,任何錯都重試/上拋
            last_err = e
            print(f"[llm] 呼叫失敗({type(e).__name__}): {str(e)[:120]}", file=sys.stderr)
            await asyncio.sleep(0.5)
    raise last_err if last_err else RuntimeError("LLM 呼叫失敗")
