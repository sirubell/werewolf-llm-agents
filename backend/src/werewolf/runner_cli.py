"""M1:純文字全 AI 跑完整一局到 console。

用法(先開好 Ollama / SSH tunnel):
    uv run python -m werewolf.runner_cli
"""
from __future__ import annotations

import asyncio

from .config import config
from .engine import run_game
from .models import ROLE_ZH, TEAM_ZH, GameState, Role, Team
from .providers import ai_provider
from .roles import build_players

PHASE_ZH = {
    "NIGHT_GUARD": "🌙 夜晚 · 守衛守護",
    "NIGHT_WOLF": "🌙 夜晚 · 狼人行動",
    "NIGHT_SEER": "🌙 夜晚 · 預言家查驗",
    "NIGHT_WITCH": "🌙 夜晚 · 女巫行動",
    "DAY_ANNOUNCE": "☀️ 白天 · 公布結果",
    "DAY_DISCUSS": "☀️ 白天 · 討論",
    "DAY_VOTE": "🗳️ 投票",
    "DAY_EXECUTE": "⚖️ 處決",
    "GAME_OVER": "🏁 遊戲結束",
}

SHOW_DEBUG = True  # 印出 AI 內心想法


def render(ev: dict) -> None:
    t = ev["type"]
    if t == "phase_change":
        label = PHASE_ZH.get(ev["phase"], ev["phase"])
        print(f"\n{'─' * 50}\n  第{ev['day']}天　{label}\n{'─' * 50}")
    elif t == "ai_thinking":
        print(f"   💭 {ev['name']} 思考中…")
    elif t == "debug_thought":
        if SHOW_DEBUG and ev.get("thought"):
            print(f"   🔍[{ev['name']} 內心] {ev['thought']}")
    elif t == "player_spoke":
        print(f"   🗣️  {ev['name']}:{ev['text']}")
    elif t == "death_announce":
        if ev["deaths"]:
            for d in ev["deaths"]:
                print(f"   💀 {d['name']} {d['cause']}。")
        else:
            print("   🕊️  昨晚平安無事,沒有人死亡。")
    elif t == "vote_result":
        tally = "、".join(f"{int(s)+1}號 {c}票" for s, c in ev["tally"].items())
        print(f"   📊 票數:{tally or '(無)'}")
        if ev["executed"] is not None:
            print(f"   ⚖️  {ev['executed']+1}號 被投票處決。")
        else:
            print("   ⚖️  平票,本輪無人出局。")
    elif t == "game_over":
        winner = TEAM_ZH[Team(ev["winner"])]
        print(f"\n{'=' * 50}\n  🏁 {winner} 獲勝!\n{'=' * 50}")
        print("  身分揭曉:")
        for r in ev["roles"]:
            print(f"    {r['name']}:{r['role']}")  # 已是繁中


async def main() -> None:
    players = build_players(human_seat=None)
    state = GameState(players=players)

    print(f"模型:{config.model} @ {config.base_url}")
    print("身分配置(僅除錯用):")
    for p in players:
        print(f"  {p.name}:{ROLE_ZH[p.role]}　性格:{p.personality}")

    async for ev in run_game(state, ai_provider, all_ai=True):
        render(ev)


if __name__ == "__main__":
    asyncio.run(main())
