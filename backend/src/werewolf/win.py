"""勝負判定。"""
from __future__ import annotations

from .models import GameState, Role, Team


def check_winner(state: GameState) -> Team | None:
    """好人:狼全滅。狼人:存活狼數 >= 存活好人數(達到平衡)。否則 None(繼續)。"""
    alive = state.alive_players()
    wolves = sum(1 for p in alive if p.role == Role.WOLF)
    villagers = sum(1 for p in alive if p.role != Role.WOLF)
    if wolves == 0:
        return Team.VILLAGE
    if wolves >= villagers:
        return Team.WOLF
    return None
