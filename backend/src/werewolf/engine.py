"""遊戲有限狀態機:async generator,yield 事件、await 決策提供者。

決策提供者抽象掉「人 vs AI」:
    async def provider(state, player, kind, payload) -> dict
kind: "speech" | "vote" | "wolf_kill" | "seer_check" | "witch"
回傳 dict 同 agent.py(含 thought / speech / target / heal / poison_target)。
"""
from __future__ import annotations

import asyncio
import random
from collections import Counter
from typing import AsyncIterator, Awaitable, Callable

from .models import ROLE_ZH, TEAM_ZH, GameState, NightActions, Phase, Role, Team
from .win import check_winner

Provider = Callable[[GameState, "object", str, dict], Awaitable[dict]]


def _public_players(state: GameState, reveal_all: bool = False) -> list[dict]:
    out = []
    for p in state.players:
        d = {"seat": p.seat, "name": p.name, "alive": p.alive, "is_human": p.is_human}
        if reveal_all or not p.alive:
            d["role"] = ROLE_ZH[p.role]  # 前端用繁中角色名
        out.append(d)
    return out


def _snapshot(state: GameState) -> dict:
    return {"type": "game_state", "players": _public_players(state),
            "phase": state.phase.value, "day": state.day}


def _phase(state: GameState, phase: Phase) -> dict:
    state.phase = phase
    return {"type": "phase_change", "phase": phase.value, "day": state.day}


def _ai_controlled(player, all_ai: bool) -> bool:
    return all_ai or not player.is_human


async def run_game(state: GameState, provider: Provider, all_ai: bool = False) -> AsyncIterator[dict]:
    yield _snapshot(state)

    while state.winner is None:
        state.day += 1
        state.night = NightActions()

        async for ev in _run_night(state, provider, all_ai):
            yield ev

        async for ev in _day_announce(state, provider, all_ai):
            yield ev
        if _maybe_finish(state):
            break

        async for ev in _day_discuss(state, provider, all_ai):
            yield ev

        async for ev in _day_vote(state, provider, all_ai):
            yield ev
        if _maybe_finish(state):
            break

        # 每天結束:每個 AI 私下反思並把總結寫進自己的記憶(整場累積資訊)
        async for ev in _day_reflect(state, provider, all_ai):
            yield ev

    yield {"type": "game_over", "winner": state.winner.value,
           "roles": [{"seat": p.seat, "name": p.name, "role": ROLE_ZH[p.role]} for p in state.players]}


def _maybe_finish(state: GameState) -> bool:
    w = check_winner(state)
    if w is not None:
        state.winner = w
        state.phase = Phase.GAME_OVER
        return True
    return False


# --------------------------------------------------------------------------- #
# 夜晚
# --------------------------------------------------------------------------- #
async def _run_night(state: GameState, provider: Provider, all_ai: bool) -> AsyncIterator[dict]:
    # --- 守衛守護 ---
    yield _phase(state, Phase.NIGHT_GUARD)
    guard = _alive_with_role(state, Role.GUARD)
    if guard:
        legal = [s for s in state.alive_seats() if s != state.last_guard_target]  # 不可連守同一人
        if legal:
            last_name = (state.name(state.last_guard_target)
                         if state.last_guard_target is not None else None)
            if _ai_controlled(guard, all_ai):
                yield {"type": "ai_thinking", "seat": guard.seat, "name": guard.name}
            dec = await provider(state, guard, "guard",
                                 {"legal": legal, "last_target_name": last_name})
            state.night.guard_target = dec["target"]
            state.last_guard_target = dec["target"]
            guard.memory.append(f"第{state.day}晚我守護了 {state.name(dec['target'])}")
            if _ai_controlled(guard, all_ai):
                yield _debug(guard, state, dec)

    # --- 狼人殺人 ---
    yield _phase(state, Phase.NIGHT_WOLF)
    wolves = state.alive_wolves()
    if wolves:
        actor = next((w for w in wolves if w.is_human), wolves[0])  # 有人類狼就由他決定刀口
        legal = [p.seat for p in state.alive_players() if p.role != Role.WOLF]
        if legal:
            # 狼人商量:拍板者以外的每隻 AI 狼,平行各提一個刀口 + 理由
            proposers = [w for w in wolves if not w.is_human and w.seat != actor.seat]
            proposals: list[tuple] = []  # (wolf, target_seat, reason)
            if proposers:
                for w in proposers:
                    if _ai_controlled(w, all_ai):
                        yield {"type": "ai_thinking", "seat": w.seat, "name": w.name}
                results = await asyncio.gather(*[
                    provider(state, w, "wolf_discuss", {
                        "legal": legal,
                        "teammates": "、".join(t.name for t in wolves if t.seat != w.seat)})
                    for w in proposers], return_exceptions=True)
                for w, dec in zip(proposers, results):
                    if isinstance(dec, Exception):
                        continue
                    tgt, reason = dec.get("target"), (dec.get("thought") or "").strip()
                    proposals.append((w, tgt, reason))
                    # 狼頻道:純 AI 觀戰可見;人類模式夜晚會被 server 隱藏(避免洩漏狼身分)
                    tname = state.name(tgt) if tgt is not None else "？"
                    yield {"type": "debug_thought", "seat": w.seat, "name": w.name,
                           "phase": state.phase.value,
                           "thought": f"🐺 提議刀 {tname}" + (f":{reason}" if reason else ""),
                           "raw": dec.get("raw", "")}

            proposal_text = "；".join(
                f"{w.name} 想刀 {state.name(t)}" + (f"({r})" if r else "")
                for (w, t, r) in proposals if t is not None) or "(沒有同伴提議)"

            if _ai_controlled(actor, all_ai):
                yield {"type": "ai_thinking", "seat": actor.seat, "name": actor.name}
            dec = await provider(state, actor, "wolf_kill", {
                "legal": legal,
                "teammates": "、".join(w.name for w in wolves if w.seat != actor.seat),
                "proposals": proposal_text})
            state.night.wolf_target = dec["target"]
            if _ai_controlled(actor, all_ai):
                yield _debug(actor, state, dec)

    # --- 預言家查驗 ---
    yield _phase(state, Phase.NIGHT_SEER)
    seer = _alive_with_role(state, Role.SEER)
    if seer:
        legal = [s for s in state.alive_seats() if s != seer.seat]
        if legal:
            if _ai_controlled(seer, all_ai):
                yield {"type": "ai_thinking", "seat": seer.seat, "name": seer.name}
            dec = await provider(state, seer, "seer_check", {"legal": legal})
            target = dec["target"]
            result = state.by_seat(target).team
            state.night.seer_target = target
            state.night.seer_result = result
            verdict = "狼人" if result == Team.WOLF else "好人"
            seer.memory.append(f"第{state.day}晚查驗 {state.name(target)} → 是【{verdict}】")
            if _ai_controlled(seer, all_ai):
                yield _debug(seer, state, dec)

    # --- 女巫 ---
    yield _phase(state, Phase.NIGHT_WITCH)
    witch = _alive_with_role(state, Role.WITCH)
    if witch:
        victim = state.night.wolf_target
        can_heal = (not state.heal_used) and victim is not None  # 解藥只能救當晚被殺者
        can_poison = not state.poison_used
        if can_heal or can_poison:  # 兩瓶都用完就不打擾女巫
            poison_legal = [s for s in state.alive_seats() if s != witch.seat]
            if _ai_controlled(witch, all_ai):
                yield {"type": "ai_thinking", "seat": witch.seat, "name": witch.name}
            dec = await provider(state, witch, "witch", {
                "victim": victim, "heal_available": can_heal,
                "poison_available": can_poison, "poison_legal": poison_legal})
            if dec.get("heal") and can_heal:
                state.night.witch_heal = True
                state.heal_used = True
            pt = dec.get("poison_target")
            if pt is not None and can_poison:
                state.night.witch_poison_target = pt
                state.poison_used = True
            if _ai_controlled(witch, all_ai):
                yield _debug(witch, state, dec)


def _alive_with_role(state: GameState, role: Role):
    for p in state.players:
        if p.alive and p.role == role:
            return p
    return None


# --------------------------------------------------------------------------- #
# 白天:公布死亡
# --------------------------------------------------------------------------- #
async def _day_announce(state: GameState, provider: Provider, all_ai: bool) -> AsyncIterator[dict]:
    yield _phase(state, Phase.DAY_ANNOUNCE)
    deaths: list[dict] = []
    killed: set[int] = set()
    poisoned: set[int] = set()

    wt = state.night.wolf_target
    if wt is not None and state.by_seat(wt).alive:
        guarded = state.night.guard_target == wt
        healed = state.night.witch_heal
        # 守護或解藥可救一條命;但「同守同救」(兩者皆有)會抵銷,反而死亡
        saved = guarded != healed
        if not saved:
            killed.add(wt)
            deaths.append({"seat": wt, "name": state.name(wt), "cause": "被狼人殺害"})

    pt = state.night.witch_poison_target
    if pt is not None and pt not in killed and state.by_seat(pt).alive:
        killed.add(pt)
        poisoned.add(pt)  # 被毒死的獵人不能開槍
        deaths.append({"seat": pt, "name": state.name(pt), "cause": "被女巫毒死"})

    for seat in killed:
        state.by_seat(seat).alive = False

    if deaths:
        names = "、".join(d["name"] for d in deaths)
        state.public_log.append(f"第{state.day}天清晨:{names} 死亡。")
    else:
        state.public_log.append(f"第{state.day}天清晨:昨晚平安無事,沒有人死亡。")

    yield {"type": "death_announce", "deaths": deaths}

    # 獵人若在夜晚死亡(且非被毒死),觸發開槍
    async for ev in _hunter_shots(state, provider, all_ai,
                                  [d["seat"] for d in deaths], poisoned):
        yield ev


async def _hunter_shots(state: GameState, provider: Provider, all_ai: bool,
                        dead_seats: list[int], poisoned: set[int]) -> AsyncIterator[dict]:
    """剛死亡者中若有獵人(且非被毒死),依序觸發開槍;被射中者也死亡。"""
    for seat in dead_seats:
        p = state.by_seat(seat)
        if p.role != Role.HUNTER or seat in poisoned:
            continue
        legal = state.alive_seats()  # 獵人已死,不在其中
        if not legal:
            continue
        if _ai_controlled(p, all_ai):
            yield {"type": "ai_thinking", "seat": p.seat, "name": p.name}
        dec = await provider(state, p, "hunter_shoot", {"legal": legal})
        if _ai_controlled(p, all_ai):
            yield _debug(p, state, dec)
        tgt = dec.get("target")
        if tgt is not None and 0 <= tgt < len(state.players) and state.by_seat(tgt).alive:
            state.by_seat(tgt).alive = False
            state.public_log.append(f"獵人 {p.name} 開槍帶走了 {state.name(tgt)}。")
            yield {"type": "death_announce",
                   "deaths": [{"seat": tgt, "name": state.name(tgt),
                               "cause": f"被獵人 {p.name} 開槍帶走"}]}
            # 若射到另一名獵人,連鎖觸發
            async for ev in _hunter_shots(state, provider, all_ai, [tgt], set()):
                yield ev


# --------------------------------------------------------------------------- #
# 白天:討論
# --------------------------------------------------------------------------- #
async def _day_discuss(state: GameState, provider: Provider, all_ai: bool) -> AsyncIterator[dict]:
    yield _phase(state, Phase.DAY_DISCUSS)
    alive = [pl for pl in state.players if pl.alive]
    if alive:
        start = random.randrange(len(alive))  # 每天隨機一人起頭,避免每輪都固定座位順序
        alive = alive[start:] + alive[:start]
        state.public_log.append(f"(本輪發言由 {alive[0].name} 開始)")
    for i, p in enumerate(alive):
        # 告知發言順序:今天誰已發言、誰還沒 → 避免替還沒發言的人捏造發言
        spoken = [q.name for q in alive[:i]]
        remaining = [q.name for q in alive[i + 1:]]
        if _ai_controlled(p, all_ai):
            yield {"type": "ai_thinking", "seat": p.seat, "name": p.name}
        dec = await provider(state, p, "speech", {"spoken": spoken, "remaining": remaining})
        speech = dec["speech"]
        state.public_log.append(f"{p.name}:{speech}")
        p.memory.append(f"第{state.day}天我發言:{speech}")  # 記住自己說過的話 → 保持前後一致
        # 發言事件直接帶上內心思考(思維透視在議事紀錄裡與發言一起呈現)
        yield {"type": "player_spoke", "seat": p.seat, "name": p.name, "text": speech,
               "thought": dec.get("thought", "") if _ai_controlled(p, all_ai) else ""}


# --------------------------------------------------------------------------- #
# 白天:投票 + 處決
# --------------------------------------------------------------------------- #
async def _day_vote(state: GameState, provider: Provider, all_ai: bool) -> AsyncIterator[dict]:
    yield _phase(state, Phase.DAY_VOTE)
    voters = [pl for pl in state.players if pl.alive
              and [s for s in state.alive_seats() if s != pl.seat]]

    # 投票是「同時進行」的:平行呼叫(asyncio.gather),延遲只多一次 round-trip。
    # 先讓 UI 顯示 AI 思考中,再一起收票、一起揭曉(人類也是先投再看結果)。
    for p in voters:
        if _ai_controlled(p, all_ai):
            yield {"type": "ai_thinking", "seat": p.seat, "name": p.name}

    async def _one_vote(p):
        legal = [s for s in state.alive_seats() if s != p.seat]
        return await provider(state, p, "vote", {"legal": legal})

    results = await asyncio.gather(*[_one_vote(p) for p in voters], return_exceptions=True)

    votes: dict[int, int] = {}
    for p, dec in zip(voters, results):
        if isinstance(dec, Exception):
            continue  # 該票作廢(理論上 provider 已內部 fallback,不會走到這)
        if _ai_controlled(p, all_ai):
            yield _debug(p, state, dec)
        votes[p.seat] = dec["target"]
        state.public_log.append(f"{p.name} 投給 {state.name(dec['target'])}")
        p.memory.append(f"第{state.day}天我投給 {state.name(dec['target'])}")  # 記住自己的投票

    yield _phase(state, Phase.DAY_EXECUTE)
    tally = Counter(votes.values())
    executed: int | None = None
    if tally:
        top = tally.most_common()
        if len(top) == 1 or top[0][1] > top[1][1]:
            executed = top[0][0]

    if executed is not None:
        state.by_seat(executed).alive = False
        state.public_log.append(f"投票結果:{state.name(executed)} 被處決出局。")
    else:
        state.public_log.append("投票結果:平票,本輪沒有人出局。")

    yield {"type": "vote_result",
           "votes": {str(voter): target for voter, target in votes.items()},  # 誰投誰(視覺化用)
           "tally": {str(seat): cnt for seat, cnt in tally.items()},
           "executed": executed}

    # 被投票出局的獵人可以開槍(投票死亡非中毒)
    if executed is not None:
        async for ev in _hunter_shots(state, provider, all_ai, [executed], set()):
            yield ev


# --------------------------------------------------------------------------- #
# 白天結束:每日反思(每個 AI 私下總結今天 → 寫入自己的記憶)
# --------------------------------------------------------------------------- #
async def _day_reflect(state: GameState, provider: Provider, all_ai: bool) -> AsyncIterator[dict]:
    """讓每個存活 AI 私下總結今天,結果存進各自記憶並以 debug_thought 顯示在思維透視。

    所有反思『平行』呼叫(asyncio.gather):N 個玩家只多一次 round-trip 的延遲,不是 N 次。
    只對 AI 控制的玩家做(人類不需要、也不會被打擾)。
    """
    reflectors = [p for p in state.alive_players() if _ai_controlled(p, all_ai)]
    if not reflectors:
        return
    results = await asyncio.gather(
        *[provider(state, p, "reflect", {}) for p in reflectors],
        return_exceptions=True,
    )
    for p, dec in zip(reflectors, results):
        if isinstance(dec, Exception):
            continue
        summary = (dec.get("thought") or "").strip()
        if not summary:
            continue
        p.memory.append(f"第{state.day}天總結:{summary}")
        yield {"type": "debug_thought", "seat": p.seat, "name": p.name,
               "phase": state.phase.value, "thought": f"📋 第{state.day}天總結:{summary}",
               "raw": dec.get("raw", "")}


# --------------------------------------------------------------------------- #
def _debug(player, state: GameState, dec: dict) -> dict:
    return {"type": "debug_thought", "seat": player.seat, "name": player.name,
            "phase": state.phase.value, "thought": dec.get("thought", ""),
            "raw": dec.get("raw", "")}
