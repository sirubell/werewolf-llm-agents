"""FastAPI + WebSocket:把 engine.run_game 的事件廣播給前端,並橋接人類動作。

啟動:
    uv run uvicorn werewolf.server:app --reload --port 8000
"""
from __future__ import annotations

import asyncio
import random

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from . import llm
from .config import config, resolve_preset
from .engine import run_game
from .models import NIGHT_PHASES, ROLE_ZH, GameState, Player
from .providers import ai_provider
from .roles import build_players, sanitize_composition

app = FastAPI(title="Werewolf Multi-Agent")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class GameSession:
    """一條 WebSocket 連線 = 一場遊戲。"""

    def __init__(self, ws: WebSocket):
        self.ws = ws
        self.state: GameState | None = None
        self.all_ai = True
        self.human_seat: int | None = None
        self.game_task: asyncio.Task | None = None
        self.pending: asyncio.Future | None = None
        self.pending_kind: str | None = None
        self.pending_options: list[int] = []

    # ---- 收訊息主迴圈 ----
    async def run(self) -> None:
        try:
            while True:
                msg = await self.ws.receive_json()
                t = msg.get("type")
                if t == "start_game":
                    await self._start(msg)
                elif t in ("human_speech", "human_vote", "human_night_action"):
                    self._resolve_human(t, msg)
        except WebSocketDisconnect:
            pass
        finally:
            if self.game_task and not self.game_task.done():
                self.game_task.cancel()

    async def _start(self, msg: dict) -> None:
        if self.game_task and not self.game_task.done():
            return  # 已有一局在跑
        mode = msg.get("mode", "all_ai")
        self.all_ai = mode != "human"
        # 開局可切換模型來源
        preset = resolve_preset(msg.get("model", ""))
        if preset:
            llm.set_provider(preset["base_url"], preset["model"], preset["api_key"])
        comp = sanitize_composition(msg.get("composition"))
        total = sum(comp.values())
        human_seat = None if self.all_ai else int(msg.get("human_seat", 0))
        if human_seat is not None and not (0 <= human_seat < total):
            human_seat = 0
        self.human_seat = human_seat
        players = build_players(composition=comp, human_seat=human_seat,
                                human_name=msg.get("human_name"))
        self.state = GameState(players=players)
        self.game_task = asyncio.create_task(self._play())

    async def _play(self) -> None:
        cur_phase = "LOBBY"
        try:
            async for ev in run_game(self.state, self._provider, all_ai=self.all_ai):
                t = ev.get("type")
                if t == "phase_change":
                    cur_phase = ev["phase"]
                # 人類模式:夜晚不可洩漏其他玩家在「思考/內心話」(會暴露誰有夜晚身分)
                if (not self.all_ai and cur_phase in NIGHT_PHASES
                        and t in ("ai_thinking", "debug_thought")):
                    continue
                self._reveal_roles(ev)
                await self.ws.send_json(ev)
        except asyncio.CancelledError:
            pass
        except Exception as e:  # noqa: BLE001
            await self.ws.send_json({"type": "error", "message": f"遊戲發生錯誤:{e}"})

    def _reveal_roles(self, ev: dict) -> None:
        """純 AI 觀戰:快照直接公開所有身分;人類模式:只讓人類看到自己的身分。"""
        if ev.get("type") != "game_state" or not self.state:
            return
        if self.all_ai:
            for p in ev["players"]:
                p["role"] = ROLE_ZH[self.state.by_seat(p["seat"]).role]
        elif self.human_seat is not None:
            role = ROLE_ZH[self.state.by_seat(self.human_seat).role]
            for p in ev["players"]:
                if p["seat"] == self.human_seat:
                    p["role"] = role

    # ---- 決策提供者:人類 or AI ----
    async def _provider(self, state: GameState, player: Player, kind: str, payload: dict) -> dict:
        if player.is_human:
            return await self._ask_human(state, player, kind, payload)
        return await ai_provider(state, player, kind, payload)

    async def _ask_human(self, state: GameState, player: Player, kind: str, payload: dict) -> dict:
        req_kind, options, context, extra = self._human_request(state, player, kind, payload)
        await self.ws.send_json({
            "type": "request_human_action",
            "kind": req_kind,
            "options": options,
            "context": context,
            **extra,
        })
        self.pending = asyncio.get_running_loop().create_future()
        self.pending_kind = kind
        self.pending_options = list(options)
        try:
            return await asyncio.wait_for(self.pending, timeout=config.human_timeout)
        except asyncio.TimeoutError:
            return self._default_human(kind, payload)
        finally:
            self.pending = None
            self.pending_kind = None
            self.pending_options = []

    def _human_request(self, state, player, kind, payload):
        names = "、".join(state.name(s) for s in payload.get("legal", []))
        if kind == "speech":
            return "speech", [], "輪到你發言,說說你的看法。", {}
        if kind == "vote":
            return "vote", payload["legal"], f"請投票處決一名玩家。可選:{names}", {}
        if kind == "wolf_kill":
            prop = payload.get("proposals", "")
            tip = f"\n同伴提議:{prop}" if prop and "沒有同伴" not in prop else ""
            return "night_action", payload["legal"], f"狼人行動:選擇今晚要殺的對象。可選:{names}{tip}", {}
        if kind == "seer_check":
            return "night_action", payload["legal"], f"預言家查驗:選擇要查驗身分的對象。可選:{names}", {}
        if kind == "guard":
            return "night_action", payload["legal"], f"守衛守護:選擇今晚要守護(免於狼刀)的對象。可選:{names}", {}
        if kind == "hunter_shoot":
            return "night_action", payload["legal"], f"獵人開槍:你死了,選擇要開槍帶走的一名玩家!可選:{names}", {}
        if kind == "witch":
            victim = payload.get("victim")
            vname = state.name(victim) if victim is not None else None
            ctx = (f"女巫行動:今晚被襲擊的是 {vname}。" if vname
                   else "女巫行動:今晚沒有人被襲擊。")
            return ("night_action", payload.get("poison_legal", []), ctx,
                    {"heal_available": payload.get("heal_available", False),
                     "poison_available": payload.get("poison_available", False),
                     "victim_name": vname})
        return "speech", [], "", {}

    # 訊息類型 ↔ 目前等待的行動種類,避免「發言時收到投票」被錯誤當成發言
    _EXPECTED = {
        "speech": "human_speech",
        "vote": "human_vote",
        "wolf_kill": "human_night_action",
        "seer_check": "human_night_action",
        "witch": "human_night_action",
        "guard": "human_night_action",
        "hunter_shoot": "human_night_action",
    }

    def _resolve_human(self, msg_type: str, msg: dict) -> None:
        if not self.pending or self.pending.done():
            return
        kind = self.pending_kind
        if msg_type != self._EXPECTED.get(kind):
            return  # 訊息類型對不上目前等待的行動 → 忽略
        try:
            if kind == "speech":
                self.pending.set_result({"thought": "", "speech": (msg.get("text") or "").strip() or "(我先不發言)"})
            elif kind in ("vote", "wolf_kill", "seer_check", "guard", "hunter_shoot"):
                target = int(msg["target"])
                if target not in self.pending_options:
                    return  # 非法目標(非存活/不可選)→ 忽略,等重送或逾時
                self.pending.set_result({"thought": "", "target": target})
            elif kind == "witch":
                pt = msg.get("poison_target")
                pt = int(pt) if pt not in (None, "", -1, "無") else None
                if pt is not None and pt not in self.pending_options:
                    pt = None  # 非法毒藥目標 → 視為不下毒
                self.pending.set_result({"thought": "", "heal": bool(msg.get("heal")), "poison_target": pt})
        except (KeyError, ValueError, TypeError):
            pass  # 格式不對就忽略,等逾時 fallback

    def _default_human(self, kind: str, payload: dict) -> dict:
        if kind == "speech":
            return {"thought": "", "speech": "(我先觀察,暫時不發言)"}
        if kind in ("vote", "wolf_kill", "seer_check"):
            legal = payload.get("legal") or [0]
            return {"thought": "", "target": random.choice(legal)}
        if kind == "witch":
            return {"thought": "", "heal": False, "poison_target": None}
        return {"thought": "", "speech": ""}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    await GameSession(ws).run()


@app.get("/health")
async def health():
    return {"ok": True, "model": llm.current_model()}
