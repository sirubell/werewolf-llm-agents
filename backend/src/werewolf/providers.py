"""決策提供者。AI provider 把 engine 的請求分派到對應 agent 函式。

人類 provider 在 server.py(發 request_human_action 並等待),此處只有全 AI 版本。
"""
from __future__ import annotations

from . import agent
from .models import GameState


async def ai_provider(state: GameState, player, kind: str, payload: dict) -> dict:
    if kind == "speech":
        return await agent.ai_speak(player, state, payload)
    if kind == "reflect":
        return await agent.ai_reflect(player, state)
    if kind == "vote":
        return await agent.ai_vote(player, state, payload["legal"])
    if kind == "wolf_discuss":
        return await agent.ai_wolf_discuss(player, state, payload["legal"], payload["teammates"])
    if kind == "wolf_kill":
        return await agent.ai_wolf_kill(player, state, payload["legal"], payload["teammates"],
                                        payload.get("proposals", ""))
    if kind == "seer_check":
        return await agent.ai_seer_check(player, state, payload["legal"])
    if kind == "guard":
        return await agent.ai_guard(player, state, payload["legal"], payload.get("last_target_name"))
    if kind == "hunter_shoot":
        return await agent.ai_hunter_shoot(player, state, payload["legal"])
    if kind == "witch":
        return await agent.ai_witch(
            player, state, payload["victim"], payload["heal_available"],
            payload["poison_available"], payload["poison_legal"])
    raise ValueError(f"未知的決策類型:{kind}")
