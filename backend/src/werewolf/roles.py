"""6 人局角色配置與玩家建立。"""
from __future__ import annotations

import random

from .models import Player, Role, Team

# 預設 6 人:2 狼 + 預言家 + 女巫 + 2 平民
DEFAULT_COMPOSITION = {"WOLF": 2, "SEER": 1, "WITCH": 1, "VILLAGER": 2}

_ROLE_ORDER = [("WOLF", Role.WOLF), ("SEER", Role.SEER), ("WITCH", Role.WITCH),
               ("HUNTER", Role.HUNTER), ("GUARD", Role.GUARD), ("VILLAGER", Role.VILLAGER)]

ROLE_TEAM = {
    Role.WOLF: Team.WOLF,
    Role.SEER: Team.VILLAGE,
    Role.WITCH: Team.VILLAGE,
    Role.HUNTER: Team.VILLAGE,
    Role.GUARD: Team.VILLAGE,
    Role.VILLAGER: Team.VILLAGE,
}

PERSONALITIES = [
    "冷靜的邏輯派,擅長分析發言裡的矛盾",
    "衝動直接,容易激動帶風向",
    "謹慎話少,常常觀察到後期才表態",
    "愛開玩笑,但偶爾一針見血",
    "自信強勢,喜歡指揮大家投票",
    "膽小怕事,容易跟風附和",
]


def build_players(composition: dict | None = None, human_seat: int | None = None,
                  human_name: str | None = None) -> list[Player]:
    """依職業配置隨機分配角色與性格。名稱一律含座號(AI 靠號碼解析投票):
    AI = '{n}號',人類 = '{名字}（{n}號）'。"""
    comp = composition or DEFAULT_COMPOSITION
    roles: list[Role] = []
    for key, role in _ROLE_ORDER:
        roles += [role] * int(comp.get(key, 0))
    random.shuffle(roles)
    num = len(roles)

    players: list[Player] = []
    for seat in range(num):
        role = roles[seat]
        is_human = human_seat is not None and seat == human_seat
        if is_human:
            nm = (human_name or "你").strip() or "你"
            name = f"{nm}（{seat + 1}號）"
        else:
            name = f"{seat + 1}號"
        players.append(
            Player(
                seat=seat,
                name=name,
                role=role,
                team=ROLE_TEAM[role],
                is_human=is_human,
                # 人數可能多於性格數,允許重複
                personality="" if is_human else random.choice(PERSONALITIES),
            )
        )

    # 開局寫入私人筆記:狼人互相知道同伴
    wolves = [p for p in players if p.role == Role.WOLF]
    for w in wolves:
        teammates = "、".join(t.name for t in wolves if t.seat != w.seat) or "(只有你一隻狼)"
        w.memory.append(f"你是狼人。你的狼人同伴是:{teammates}。")

    return players


def sanitize_composition(comp: dict | None) -> dict:
    """把前端送來的職業配置夾到合法範圍;不合理就退回預設。
    規則:至少 4 人、最多 12 人、至少 1 狼、且狼人數必須 < 好人數(否則開局即分勝負)。
    """
    if not isinstance(comp, dict):
        return dict(DEFAULT_COMPOSITION)

    def g(key: str, default: int, lo: int, hi: int) -> int:
        try:
            return max(lo, min(hi, int(comp.get(key, default))))
        except (TypeError, ValueError):
            return default

    wolves = g("WOLF", 2, 1, 5)
    seer = g("SEER", 1, 0, 1)
    witch = g("WITCH", 1, 0, 1)
    hunter = g("HUNTER", 0, 0, 1)
    guard = g("GUARD", 0, 0, 1)
    villagers = g("VILLAGER", 2, 0, 8)
    good = seer + witch + hunter + guard + villagers
    total = wolves + good
    if total < 4 or total > 12 or wolves >= good:
        return dict(DEFAULT_COMPOSITION)
    return {"WOLF": wolves, "SEER": seer, "WITCH": witch,
            "HUNTER": hunter, "GUARD": guard, "VILLAGER": villagers}
