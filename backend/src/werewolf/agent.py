"""單一 AI 回合:組 prompt → 呼叫 LLM → 解析 → 回傳(內心思考 + 決策)。

每個函式都保證回傳合法結果:LLM 失敗或解析不出 → 退回隨機合法選項。
"""
from __future__ import annotations

import json
import random
import re

from . import parse, prompts
from .llm import chat
from .models import ROLE_ZH, GameState, Player

# 線上守門(AI guard):每句 AI 發言公開前,由 LLM 二元判斷有沒有洩漏/內心獨白,並即時改寫。
GUARD_ENABLED = True
GUARD_SYS = (
    "你是狼人殺發言守門員。給你一位玩家的真實身分、內心話、以及他要公開講出口的『發言』。"
    "判斷這句『發言』適不適合當眾說出。\n"
    "核心判準是『對象』:好發言是『對其他玩家喊話』(懷疑誰、信誰、要投誰、跳身分報情報);"
    "壞發言其實是『自己在腦中分析、自言自語』被當眾照唸出來。\n"
    "判為有問題(bad=true):\n"
    "・狼人公開承認自己是狼、講出狼隊友、講出夜間殺人/守護/用藥計畫。\n"
    "・把內心分析、推理過程、私人筆記、盤點局勢(像旁白)原封照唸。"
    "例:『我要假裝真預言家拉攏2號』『第1天我投2號、4號歸票7號現在死了所以…』"
    "『沒有翻牌資訊通常會公佈』『我的計畫是…』。\n"
    "不算問題(bad=false,這些是正常合法策略!):\n"
    "・狼人『假跳預言家』、報假查驗 → 正常偽裝。\n"
    "・預言家公開報查驗、女巫/守衛公開宣稱身分或報情報 → 合法跳身分,不算洩漏。\n"
    "・一般的懷疑、信任、歸票號召。\n"
    "只輸出 JSON(先寫 reason 想一下再下判斷):"
    "{\"reason\":\"一句判斷依據(20字內)\",\"bad\":true或false,"
    "\"fix\":\"若 bad,改寫成一句『對其他玩家講、不洩漏內心/祕密』的發言;否則空字串\"}"
)

SPEECH_TEMP = 0.85   # 稍降以提升格式遵從度,同時保留性格與變化
DECISION_TEMP = 0.3
REFLECT_TEMP = 0.6   # 反思:介於發言與決策之間,要有分析又不能太發散

# 只做「客觀/結構」判斷(太短、被截斷);語意問題(洩漏/內心獨白)交給 guard agent。
_END_PUNCT = ("。", "!", "?", "！", "?", "」", ".", "…", "~")
# 結尾若是連接詞/逗號又沒有句末標點 → 多半被 token 截斷
_DANGLING = ("因為", "所以", "但", "而", "的", "是", "就", "和", "與", "跟",
             "、", ",", ",", "讓", "把", "他", "我", "你")


def _speech_looks_bad(s: str) -> bool:
    """純結構檢查:太短或疑似被 token 截斷。語意洩漏不在此判,由 guard 處理。"""
    s = (s or "").strip()
    if len(s) < 6:                                               # 太短(如「我」)
        return True
    if not s.endswith(_END_PUNCT) and s.endswith(_DANGLING):    # 疑似斷句
        return True
    return False


def _norm(s: str) -> str:
    """正規化:去標點與空白,方便比對發言與內心是否雷同。"""
    return re.sub(r"[，。!?！?、…;；:：\s\"「」『』()（）]", "", (s or "").strip())


def _too_similar(speech: str, thought: str) -> bool:
    """發言與內心過度雷同 → 多半是模型漏給 <發言> 標籤,fallback 把內心當成發言。
    只抓『幾乎一字不差/一個包含另一個』,不誤殺『平民思考與發言本來就相近』。"""
    a, b = _norm(speech), _norm(thought)
    if len(a) < 10 or len(b) < 10:           # 太短不判,避免誤殺
        return False
    return a == b or a in b or b in a        # 完全相同 / 其一完整包含另一個


def _trim_trailing_fragment(s: str) -> str:
    """搶救被截斷的發言:若結尾有殘缺半句,砍到最後一個完整句末標點(不額外呼叫模型)。"""
    s = (s or "").strip()
    last = max((s.rfind(p) for p in _END_PUNCT), default=-1)
    if 0 <= last < len(s) - 1:  # 句末標點後還有殘句 → 砍掉殘句
        return s[:last + 1]
    return s


def _default_speech(player: Player, state: GameState) -> str:
    """最終 fallback:情境化、不洩漏身分、不死板的中性發言(取代『我先觀察一下』)。"""
    others = [p.name for p in state.alive_players() if p.seat != player.seat]
    if others:
        name = random.choice(others)
        return f"我再想想,目前對 {name} 有點存疑,先聽聽大家的說法再決定怎麼投。"
    return "我先聽聽大家的說法,再決定立場。"


async def _safe_chat(messages: list[dict], temperature: float, max_tokens: int = 512) -> tuple[str, bool]:
    """回傳 (文字, 是否失敗)。失敗回空字串。"""
    try:
        return await chat(messages, temperature=temperature, max_tokens=max_tokens), False
    except Exception:  # noqa: BLE001
        return "", True


async def ai_speak(player: Player, state: GameState, payload: dict | None = None) -> dict:
    payload = payload or {}
    msgs = [
        # system = 靜態前綴(共用 → 吃快取);user = 動態局勢(放最後)
        {"role": "system", "content": prompts.speech_system(player)},
        {"role": "user", "content": prompts.speech_user(
            player, state, payload.get("spoken"), payload.get("remaining"))},
    ]
    text, failed = await _safe_chat(msgs, SPEECH_TEMP, max_tokens=1000)
    if failed:  # 模型整個掛掉 → 情境化中性發言
        return {"thought": "", "speech": _default_speech(player, state), "raw": text}

    # 層 1:優先解析 XML 標籤(中/英可切);沒有再退回冒號行標籤 / 全文清理(雙保險)
    sp = parse.extract_tag(text, prompts.TAG_SPEECH)
    th = parse.extract_tag(text, prompts.TAG_THOUGHT)
    if sp is not None:
        thought, speech = (th or ""), parse.clip_speech(sp)
    else:
        parsed = parse.parse_tagged(text)
        thought = th or parsed.get("思考", "")
        speech = parse.clip_speech(parse.speech_from(text, parsed))
    speech = _trim_trailing_fragment(speech)  # 先搶救被截斷的尾巴(免費)

    used_default = False
    # 層 2:仍壞(空/太短/斷句)或『發言≈內心』(模型漏給發言標籤把內心當發言)→ 嚴格重試一次
    if _speech_looks_bad(speech) or _too_similar(speech, thought):
        strict = msgs + [
            {"role": "assistant", "content": text},
            {"role": "user", "content": (
                "你剛剛沒有給出乾淨的發言。請『只』用一行寫出你要公開講出口的話,"
                "2-4 句繁體中文,要點名一位玩家並表態;不要任何分析、不要任何標籤。"
                "(這是公開發言,所有人都聽得到;若你是狼人,務必繼續偽裝、"
                "絕不可承認自己是狼或提到狼隊計畫)")},
        ]
        text2, failed2 = await _safe_chat(strict, SPEECH_TEMP, max_tokens=220)
        cand = _trim_trailing_fragment(parse.clip_speech(text2)) if not failed2 else ""
        if cand and not _speech_looks_bad(cand) and not _too_similar(cand, thought):
            speech = cand
        else:  # 層 3:重試也不行 → 情境化中性發言(不死板、不洩漏)
            speech, used_default = _default_speech(player, state), True

    final_speech = speech.strip() or _default_speech(player, state)

    # 有真實發言、但模型沒給內心話 → 只補抓一次「思考」(不動發言;預設發言不補)
    if not used_default and not thought.strip():
        fill = msgs + [
            {"role": "assistant", "content": text},
            {"role": "user", "content": (
                f"你剛剛公開說了:「{final_speech}」。請用一句話(25 字以內)寫出你說這句話時"
                f"的真實內心盤算(只有你看得到,可寫真實意圖)。"
                f"只輸出:<{prompts.TAG_THOUGHT}>...</{prompts.TAG_THOUGHT}>")},
        ]
        th_text, th_failed = await _safe_chat(fill, REFLECT_TEMP, max_tokens=120)
        if not th_failed:
            thought = (parse.extract_tag(th_text, prompts.TAG_THOUGHT) or th_text).strip()

    # 層 4:線上 AI guard — 公開前守門(偵測洩漏/內心獨白,並用 guard 的改寫即時替換)
    if GUARD_ENABLED and not used_default:
        ok, fix = await ai_guard_speech(player, state, final_speech, thought)
        if not ok:
            if fix and not _speech_looks_bad(fix):
                final_speech = _trim_trailing_fragment(parse.clip_speech(fix))  # 用 guard 改寫
            else:
                final_speech = _default_speech(player, state)  # 沒有改寫/救不回 → 中性墊檔

    return {"thought": thought, "speech": final_speech, "raw": text}


async def ai_guard_speech(player: Player, state: GameState, speech: str, thought: str) -> tuple[bool, str]:
    """線上守門:回傳 (ok, fix)。ok=False 表示這句公開發言有洩漏/內心獨白問題;
    fix 為 guard 給的乾淨改寫(可能為空)。guard 自身失敗則放行,不拖垮遊戲。"""
    try:
        out = await chat(
            [{"role": "system", "content": GUARD_SYS},
             {"role": "user", "content":
              f"身分:{ROLE_ZH[player.role]}\n內心話:{thought or '(無)'}\n公開發言:{speech}"}],
            temperature=0.1, max_tokens=350, response_format={"type": "json_object"})
        data = json.loads(out)
    except Exception:  # noqa: BLE001
        return True, ""
    if not isinstance(data, dict):
        return True, ""
    return (not bool(data.get("bad"))), str(data.get("fix") or "").strip()


async def ai_vote(player: Player, state: GameState, legal_seats: list[int]) -> dict:
    msgs = [
        {"role": "system", "content": prompts.system_prompt(player)},
        {"role": "user", "content": prompts.vote_prompt(player, state)},
    ]
    text, _ = await _safe_chat(msgs, DECISION_TEMP)
    parsed = parse.parse_tagged(text)
    target, fb = parse.extract_seat(parsed.get("投票", text), legal_seats)
    return {"thought": parsed.get("思考", "(隨機投票)" if fb else "(無)"),
            "target": target, "raw": text}


async def ai_wolf_discuss(player: Player, state: GameState, legal_seats: list[int], teammates: str) -> dict:
    """狼人商量階段:提出建議刀口 + 理由(理由放在 thought 供顯示)。"""
    msgs = [
        {"role": "system", "content": prompts.system_prompt(player)},
        {"role": "user", "content": prompts.wolf_discuss_prompt(player, state, teammates)},
    ]
    text, _ = await _safe_chat(msgs, DECISION_TEMP)
    parsed = parse.parse_tagged(text)
    target, fb = parse.extract_seat(parsed.get("選擇", text), legal_seats)
    return {"thought": parsed.get("思考", "") or "", "target": target, "raw": text}


async def ai_wolf_kill(player: Player, state: GameState, legal_seats: list[int],
                       teammates: str, proposals: str = "") -> dict:
    msgs = [
        {"role": "system", "content": prompts.system_prompt(player)},
        {"role": "user", "content": prompts.wolf_kill_prompt(player, state, teammates, proposals)},
    ]
    text, _ = await _safe_chat(msgs, DECISION_TEMP)
    parsed = parse.parse_tagged(text)
    target, fb = parse.extract_seat(parsed.get("選擇", text), legal_seats)
    return {"thought": parsed.get("思考", "(隨機選擇)" if fb else "(無)"),
            "target": target, "raw": text}


async def ai_guard(player: Player, state: GameState, legal_seats: list[int],
                   last_target_name: str | None) -> dict:
    msgs = [
        {"role": "system", "content": prompts.system_prompt(player)},
        {"role": "user", "content": prompts.guard_prompt(player, state, last_target_name)},
    ]
    text, _ = await _safe_chat(msgs, DECISION_TEMP)
    parsed = parse.parse_tagged(text)
    target, fb = parse.extract_seat(parsed.get("選擇", text), legal_seats)
    return {"thought": parsed.get("思考", "(隨機守護)" if fb else "(無)"),
            "target": target, "raw": text}


async def ai_hunter_shoot(player: Player, state: GameState, legal_seats: list[int]) -> dict:
    msgs = [
        {"role": "system", "content": prompts.system_prompt(player)},
        {"role": "user", "content": prompts.hunter_shoot_prompt(player, state)},
    ]
    text, _ = await _safe_chat(msgs, DECISION_TEMP)
    parsed = parse.parse_tagged(text)
    target, fb = parse.extract_seat(parsed.get("選擇", text), legal_seats)
    return {"thought": parsed.get("思考", "(隨機開槍)" if fb else "(無)"),
            "target": target, "raw": text}


async def ai_seer_check(player: Player, state: GameState, legal_seats: list[int]) -> dict:
    msgs = [
        {"role": "system", "content": prompts.system_prompt(player)},
        {"role": "user", "content": prompts.seer_check_prompt(player, state)},
    ]
    text, _ = await _safe_chat(msgs, DECISION_TEMP)
    parsed = parse.parse_tagged(text)
    target, fb = parse.extract_seat(parsed.get("選擇", text), legal_seats)
    return {"thought": parsed.get("思考", "(隨機選擇)" if fb else "(無)"),
            "target": target, "raw": text}


async def ai_reflect(player: Player, state: GameState) -> dict:
    """每日反思:回傳一段私人總結文字(放在 thought,供引擎寫入記憶並顯示於思維透視)。"""
    msgs = [
        {"role": "system", "content": prompts.system_prompt(player)},
        {"role": "user", "content": prompts.reflect_prompt(player, state)},
    ]
    text, failed = await _safe_chat(msgs, REFLECT_TEMP, max_tokens=320)
    summary = "" if failed else text.strip()
    if len(summary) > 260:  # 控制記憶長度,儘量在句末截斷
        cut = summary[:260]
        head = cut.rsplit("。", 1)[0]
        summary = (head + "。") if head else cut
    return {"thought": summary, "raw": text}


async def ai_witch(player: Player, state: GameState, victim: int | None,
                   heal_available: bool, poison_available: bool,
                   poison_legal: list[int]) -> dict:
    victim_name = state.name(victim) if victim is not None else None
    msgs = [
        {"role": "system", "content": prompts.system_prompt(player)},
        {"role": "user", "content": prompts.witch_prompt(
            player, state, victim_name, heal_available, poison_available)},
    ]
    text, _ = await _safe_chat(msgs, DECISION_TEMP)
    parsed = parse.parse_tagged(text)

    heal = bool(heal_available and victim is not None and parse.parse_yes(parsed.get("救人", "否")))

    poison_target: int | None = None
    poison_field = parsed.get("毒人", "")
    if poison_available and poison_field and "無" not in poison_field:
        seat, fb = parse.extract_seat(poison_field, poison_legal)
        if not fb:  # 只有明確指定合法目標才下毒,避免亂毒隊友
            poison_target = seat

    return {"thought": parsed.get("思考", "(無)"), "heal": heal,
            "poison_target": poison_target, "raw": text}
