"""遊戲核心資料模型:角色、陣營、階段、玩家、遊戲狀態。"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Role(str, Enum):
    WOLF = "WOLF"
    SEER = "SEER"
    WITCH = "WITCH"
    HUNTER = "HUNTER"
    GUARD = "GUARD"
    VILLAGER = "VILLAGER"


class Team(str, Enum):
    WOLF = "WOLF"
    VILLAGE = "VILLAGE"


class Phase(str, Enum):
    LOBBY = "LOBBY"
    NIGHT_GUARD = "NIGHT_GUARD"
    NIGHT_WOLF = "NIGHT_WOLF"
    NIGHT_SEER = "NIGHT_SEER"
    NIGHT_WITCH = "NIGHT_WITCH"
    DAY_ANNOUNCE = "DAY_ANNOUNCE"
    DAY_DISCUSS = "DAY_DISCUSS"
    DAY_VOTE = "DAY_VOTE"
    DAY_EXECUTE = "DAY_EXECUTE"
    GAME_OVER = "GAME_OVER"


ROLE_ZH = {
    Role.WOLF: "狼人",
    Role.SEER: "預言家",
    Role.WITCH: "女巫",
    Role.HUNTER: "獵人",
    Role.GUARD: "守衛",
    Role.VILLAGER: "平民",
}

TEAM_ZH = {
    Team.WOLF: "狼人陣營",
    Team.VILLAGE: "好人陣營",
}

# 夜晚階段(人類模式用來隱藏他人「思考中」,避免洩漏誰有夜晚身分)
NIGHT_PHASES = {
    Phase.NIGHT_GUARD.value, Phase.NIGHT_WOLF.value,
    Phase.NIGHT_SEER.value, Phase.NIGHT_WITCH.value,
}


@dataclass
class Player:
    seat: int
    name: str          # 顯示名稱,一律 "{seat+1}號"
    role: Role
    team: Team
    alive: bool = True
    is_human: bool = False
    personality: str = ""
    memory: list[str] = field(default_factory=list)  # 私人筆記(預言家查驗結果、狼人同伴…)


@dataclass
class NightActions:
    guard_target: int | None = None
    wolf_target: int | None = None
    seer_target: int | None = None
    seer_result: Team | None = None
    witch_heal: bool = False
    witch_poison_target: int | None = None


@dataclass
class GameState:
    players: list[Player]
    phase: Phase = Phase.LOBBY
    day: int = 0
    public_log: list[str] = field(default_factory=list)   # 給 LLM 的繁中文字 log
    night: NightActions = field(default_factory=NightActions)
    heal_used: bool = False
    poison_used: bool = False
    last_guard_target: int | None = None  # 守衛不可連續兩晚守同一人
    winner: Team | None = None

    # --- 便利查詢 ---
    def by_seat(self, seat: int) -> Player:
        return self.players[seat]

    def alive_players(self) -> list[Player]:
        return [p for p in self.players if p.alive]

    def alive_seats(self) -> list[int]:
        return [p.seat for p in self.players if p.alive]

    def alive_wolves(self) -> list[Player]:
        return [p for p in self.players if p.role == Role.WOLF and p.alive]

    def name(self, seat: int) -> str:
        return self.players[seat].name
