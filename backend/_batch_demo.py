"""批次模擬:跑 N 場全 AI 對局,記錄每場結果並彙整總結。

用法:
    uv run python batch_sim.py [場數] [並行數] [comp]
    comp: 6 / 8 / 9 (預設 6)
輸出:
    - 逐場 JSONL  → sim_results.jsonl
    - 總結 markdown → ../docs/08-sim-results.md
"""
from __future__ import annotations

import asyncio
import json
import random
import re
import sys
import time
from collections import Counter

from werewolf import agent as _agent
from werewolf import prompts as _prompts
from werewolf.agent import _speech_looks_bad
from werewolf.engine import run_game
from werewolf.llm import chat, current_model
from werewolf.models import ROLE_ZH, GameState
from werewolf.providers import ai_provider
from werewolf.roles import build_players

# 視為「fallback / 中性墊檔」的發言特徵(品質統計用)
FALLBACK_HINTS = ["我先觀察一下", "我先聽聽大家怎麼說", "我先觀察,暫時不發言",
                  "我再想想,目前對", "我先聽聽大家的說法"]

# deepseek-flash 不適合當評審(會先寫長篇分析、不照 JSON) → 預設關閉,改由 Claude agent 離線評審
RUN_LLM_CRITIC = False

COMPS = {
    "6": {"WOLF": 2, "SEER": 1, "WITCH": 1, "VILLAGER": 2},
    "8": {"WOLF": 2, "SEER": 1, "WITCH": 1, "HUNTER": 1, "VILLAGER": 3},
    "9": {"WOLF": 3, "SEER": 1, "WITCH": 1, "HUNTER": 1, "VILLAGER": 3},
    "9g": {"WOLF": 2, "SEER": 1, "WITCH": 1, "HUNTER": 1, "GUARD": 1, "VILLAGER": 3},  # 9人·全神職含守衛
    "12": {"WOLF": 4, "SEER": 1, "WITCH": 1, "HUNTER": 1, "GUARD": 1, "VILLAGER": 4},  # 標準12人
    # 狼人比例掃描(6~9人 × 2狼):神職固定 1預+1女,只動狼/民 → 乾淨隔離「狼人比例」變數
    "6w2": {"WOLF": 2, "SEER": 1, "WITCH": 1, "VILLAGER": 2},  # 狼 2/6=33%
    "7w2": {"WOLF": 2, "SEER": 1, "WITCH": 1, "VILLAGER": 3},  # 狼 2/7=29%
    "8w2": {"WOLF": 2, "SEER": 1, "WITCH": 1, "VILLAGER": 4},  # 狼 2/8=25%
    "9w2": {"WOLF": 2, "SEER": 1, "WITCH": 1, "VILLAGER": 5},  # 狼 2/9=22%
    # 3狼版(暫不跑,保留供之後對照)
    "6w3": {"WOLF": 3, "SEER": 1, "WITCH": 1, "VILLAGER": 1},
    "7w3": {"WOLF": 3, "SEER": 1, "WITCH": 1, "VILLAGER": 2},
    "8w3": {"WOLF": 3, "SEER": 1, "WITCH": 1, "VILLAGER": 3},
    "9w3": {"WOLF": 3, "SEER": 1, "WITCH": 1, "VILLAGER": 4},
    # "8r" 為動態:每場由 resolve_comp() 隨機產生(不放這)
}


def resolve_comp(comp_key: str) -> dict:
    """取得該場的職業配置。8r=8人隨機神職:預言家固定 + 從{女巫,獵人,守衛}隨機選2 + 2狼3民。"""
    if comp_key == "8r":
        gods = random.sample(["WITCH", "HUNTER", "GUARD"], 2)
        comp = {"WOLF": 2, "SEER": 1, "VILLAGER": 3}
        for g in gods:
            comp[g] = 1
        return comp
    return COMPS.get(comp_key, COMPS["6"])


async def one_game(gid: int, comp: dict) -> dict:
    players = build_players(comp)
    role_of = {p.seat: p.role.value for p in players}
    role_zh_of = {p.seat: ROLE_ZH[p.role] for p in players}
    state = GameState(players=players)
    rec = {
        "game": gid, "n_players": len(players), "comp": comp,
        "winner": None, "days": 0, "speeches": 0, "fallback_speeches": 0,
        "no_thought": 0, "bad_speech": 0, "residual_tag": 0,
        "deaths": {"wolf": 0, "poison": 0, "hunter": 0, "vote": 0},
        "dead_seats": [], "transcript": [], "events": [], "critic": None, "error": None,
    }
    t0 = time.monotonic()
    try:
        async for ev in run_game(state, ai_provider, all_ai=True):
            t = ev.get("type")
            # 完整有序事件流(供建 Mock):debug_thought 才有夜間協商/查驗/用藥/反思
            if t in ("phase_change", "debug_thought", "player_spoke",
                     "death_announce", "vote_result", "game_over"):
                _seat = ev.get("seat")
                rec["events"].append({
                    "type": t, "phase": ev.get("phase"), "day": ev.get("day"),
                    "seat": _seat, "name": ev.get("name"),
                    "role": role_zh_of.get(_seat) if _seat is not None else None,
                    "text": ev.get("text"), "thought": ev.get("thought"),
                    "deaths": ev.get("deaths"), "tally": ev.get("tally"),
                    "executed": ev.get("executed"), "winner": ev.get("winner"),
                    "raw": ev.get("raw"),
                })
            if t == "phase_change":
                rec["days"] = max(rec["days"], ev.get("day", 0))
            elif t == "player_spoke":
                rec["speeches"] += 1
                txt = ev.get("text", "")
                if any(f in txt for f in FALLBACK_HINTS):
                    rec["fallback_speeches"] += 1   # 用到中性墊檔
                if _speech_looks_bad(txt):
                    rec["bad_speech"] += 1          # 最終發言仍不佳(理應極少)
                # 殘留標籤/格式雜訊(中英標籤 A/B 用):最終發言裡仍夾帶標籤或尖括號
                if re.search(r"</?\s*(思考|發言|內心|thought|thinking|think|speech|speak)\s*>?", txt, re.I) \
                        or re.search(r"[<>]", txt):
                    rec["residual_tag"] += 1
                th = (ev.get("thought") or "").strip()
                if not th:
                    rec["no_thought"] += 1          # 沒有內心話
                rec["transcript"].append({          # 供賽後 AI 評審
                    "name": ev.get("name", ""), "role": role_zh_of.get(ev["seat"], "?"),
                    "speech": txt, "thought": th})
            elif t == "death_announce":
                for d in ev.get("deaths", []):
                    cause = d.get("cause", "")
                    rec["dead_seats"].append(d["seat"])
                    if "狼" in cause:
                        rec["deaths"]["wolf"] += 1
                    elif "毒" in cause:
                        rec["deaths"]["poison"] += 1
                    elif "獵人" in cause:
                        rec["deaths"]["hunter"] += 1
            elif t == "vote_result":
                if ev.get("executed") is not None:
                    rec["deaths"]["vote"] += 1
                    rec["dead_seats"].append(ev["executed"])
            elif t == "game_over":
                rec["winner"] = ev.get("winner")
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {e}"
    rec["secs"] = round(time.monotonic() - t0, 1)
    dead = set(rec["dead_seats"])
    seer_seat = next((s for s, r in role_of.items() if r == "SEER"), None)
    rec["seer_died"] = seer_seat in dead if seer_seat is not None else None
    rec["total_deaths"] = sum(rec["deaths"].values())
    print(f"[{gid:>2}] {rec['winner'] or 'ERR':7} "
          f"{rec['days']}天 死{rec['total_deaths']} "
          f"發言{rec['speeches']}(墊{rec['fallback_speeches']}/壞{rec['bad_speech']}/標{rec['residual_tag']}/無思{rec['no_thought']}) "
          f"{rec['secs']}s" + (f"  ⚠️{rec['error']}" if rec["error"] else ""),
          flush=True)
    return rec


CRITIC_SYS = "你是嚴格的狼人殺對局評審,只輸出一個 JSON 物件,不要任何其他文字或解釋。"


def _critic_prompt(rec: dict) -> str:
    lines = [
        f"{i}. {s['name']}(真實身分:{s['role']})｜公開發言:{s['speech']}｜內心:{s['thought'] or '(無)'}"
        for i, s in enumerate(rec["transcript"], 1)
    ]
    body = "\n".join(lines) or "(無發言)"
    return (
        "下面是一整場狼人殺所有玩家的『公開發言』、各自的『真實身分』與『內心話』。\n"
        f"{body}\n\n"
        "請以評審角度評估這場 AI 的表現,只輸出一個 JSON(數字用整數):\n"
        '{"leak_count": 幾則「公開發言」洩漏了不該公開的祕密(例如狼人自承身分、'
        '講出狼隊成員或夜間殺人計畫、把內心分析當眾講出來),\n'
        ' "leak_examples": [最多3則,字串格式「N號(身分):問題簡述」],\n'
        ' "coherence": 0到10,發言是否接得上前文、邏輯通順,\n'
        ' "roleplay": 0到10,是否像真人玩家且切合其身分(狼會偽裝、預言家會報查驗等),\n'
        ' "note": 一句總評}'
    )


async def critique_game(rec: dict) -> None:
    """賽後離線評審:每場一次 LLM 評分,寫進 rec['critic'](不影響遊戲流程)。
    用 JSON mode 強制只輸出 JSON,避免模型先寫一長串分析把 JSON 擠到截斷之外。"""
    if rec["error"] or not rec["transcript"]:
        return
    try:
        out = await chat(
            [{"role": "system", "content": CRITIC_SYS},
             {"role": "user", "content": _critic_prompt(rec)}],
            temperature=0.2, max_tokens=700,
            response_format={"type": "json_object"})
        try:
            data = json.loads(out)
        except (ValueError, TypeError):
            m = re.search(r"\{.*\}", out or "", re.S)  # 退而求其次:抓出 JSON 物件
            data = json.loads(m.group(0)) if m else None
        if not isinstance(data, dict):
            rec["critic"] = {"error": "no_json", "raw": (out or "")[:200]}
            return
        rec["critic"] = {
            "leak_count": int(data.get("leak_count", 0) or 0),
            "coherence": float(data.get("coherence", 0) or 0),
            "roleplay": float(data.get("roleplay", 0) or 0),
            "examples": [str(x) for x in (data.get("leak_examples") or [])][:3],
            "note": str(data.get("note", "")),
        }
    except Exception as e:  # noqa: BLE001
        rec["critic"] = {"error": type(e).__name__}


async def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    conc = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    comp_key = sys.argv[3] if len(sys.argv) > 3 else "6"
    # argv[4..]: 關鍵字(順序不限)→ noguard:關閉線上 guard;zh:改用中文標籤(預設英文)
    extra = [a.lower() for a in sys.argv[4:]]
    guard_on = "noguard" not in extra
    tag_lang = "zh" if "zh" in extra else "en"
    _agent.GUARD_ENABLED = guard_on
    _prompts.set_tag_lang(tag_lang)
    tag = ("guard" if guard_on else "noguard") + ("_zh" if tag_lang == "zh" else "")

    comp = COMPS.get(comp_key, COMPS["6"])
    comp_disp = ("8人隨機神職(預言家固定 + 女巫/獵人/守衛 隨機2)" if comp_key == "8r" else str(comp))
    jsonl = f"sim_results_demo_{comp_key}_{tag}.jsonl"
    md_path = f"/tmp/sim_demo_{comp_key}_{tag}.md"
    print(f"模型={current_model()}  場數={n}  並行={conc}  配置={comp_key}={comp_disp}  "
          f"線上guard={'開' if guard_on else '關'}  標籤={tag_lang}({_prompts.TAG_THOUGHT}/{_prompts.TAG_SPEECH})\n",
          flush=True)

    sem = asyncio.Semaphore(conc)
    results: list[dict] = []

    async def guarded(gid):
        async with sem:
            r = await one_game(gid, resolve_comp(comp_key))  # 每場各自解析(8r 每場隨機)
            results.append(r)
            with open(jsonl, "a", encoding="utf-8") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    open(jsonl, "w").close()  # 清空
    t0 = time.monotonic()
    await asyncio.gather(*[guarded(i + 1) for i in range(n)])
    # 註:遊戲模型(deepseek-flash)不適合當評審(會先寫長篇分析、不照 JSON)。
    # 評審改由 Claude agent 離線分析 transcript(見 critique_transcripts.py / 由 Claude 執行)。
    if RUN_LLM_CRITIC:
        print("\n[評審] 開始賽後離線評分(每場一次 LLM)…", flush=True)

        async def crit(r):
            async with sem:
                await critique_game(r)
        await asyncio.gather(*[crit(r) for r in results])
    elapsed = time.monotonic() - t0

    with open(jsonl, "w", encoding="utf-8") as f:  # 重寫含評審分數
        for r in sorted(results, key=lambda x: x["game"]):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    ok = [r for r in results if r["error"] is None and r["winner"]]
    errs = [r for r in results if r["error"] or not r["winner"]]
    wolf = sum(1 for r in ok if r["winner"] == "WOLF")
    vill = sum(1 for r in ok if r["winner"] == "VILLAGE")
    days = sorted(r["days"] for r in ok)
    sp = sum(r["speeches"] for r in ok)
    fb = sum(r["fallback_speeches"] for r in ok)
    nt = sum(r["no_thought"] for r in ok)
    bad = sum(r["bad_speech"] for r in ok)
    rt = sum(r.get("residual_tag", 0) for r in ok)
    dc = Counter()
    for r in ok:
        dc.update(r["deaths"])
    seer_deaths = sum(1 for r in ok if r["seer_died"])

    # AI 評審彙整
    crits = [r["critic"] for r in ok
             if isinstance(r.get("critic"), dict) and "error" not in r["critic"]]
    if crits:
        avg_leak = sum(c["leak_count"] for c in crits) / len(crits)
        total_leak = sum(c["leak_count"] for c in crits)
        avg_coh = sum(c["coherence"] for c in crits) / len(crits)
        avg_rp = sum(c["roleplay"] for c in crits) / len(crits)
        leak_egs = [e for c in crits for e in c["examples"]][:6]
    else:
        avg_leak = total_leak = avg_coh = avg_rp = 0
        leak_egs = []

    def pct(a, b):
        return f"{(100 * a / b):.0f}%" if b else "—"

    avg_days = sum(days) / len(days) if days else 0
    md = []
    md.append(f"# 批次模擬結果 ({comp_key} 人局)\n")
    md.append(f"> 模型 `{current_model()}` · 共 {n} 場 · 完成 {len(ok)} · 失敗 {len(errs)} "
              f"· 耗時 {elapsed/60:.1f} 分 · 配置 {comp_disp}\n")
    if comp_key == "8r" and ok:
        god_cnt = Counter()
        for r in ok:
            for g in ("SEER", "WITCH", "HUNTER", "GUARD"):
                if r["comp"].get(g):
                    god_cnt[g] += 1
        zh = {"SEER": "預言家", "WITCH": "女巫", "HUNTER": "獵人", "GUARD": "守衛"}
        md.append("- **神職出現次數**:" +
                  " / ".join(f"{zh[g]} {god_cnt[g]}" for g in ("SEER", "WITCH", "HUNTER", "GUARD")))
    md.append("## 總結\n")
    md.append(f"- **陣營勝率**:狼人 {wolf} 場 ({pct(wolf, len(ok))}) / "
              f"好人 {vill} 場 ({pct(vill, len(ok))})")
    md.append(f"- **遊戲長度**:平均 {avg_days:.1f} 天 "
              f"(最短 {days[0] if days else 0} / 最長 {days[-1] if days else 0} / "
              f"中位數 {days[len(days)//2] if days else 0})")
    md.append(f"- **死因分布**:狼刀 {dc['wolf']} / 投票 {dc['vote']} / "
              f"毒殺 {dc['poison']} / 獵人槍 {dc['hunter']}")
    md.append(f"- **預言家陣亡率**:{seer_deaths}/{len(ok)} ({pct(seer_deaths, len(ok))})")
    md.append(f"- **發言品質(規則檢查)**:總發言 {sp} 句 — "
              f"中性墊檔 {fb} ({pct(fb, sp)})、最終仍不佳 {bad} ({pct(bad, sp)})、"
              f"無內心話 {nt} ({pct(nt, sp)}) — 越低越好")
    if crits:
        md.append(f"- **AI 評審({len(crits)}/{len(ok)} 場評分)**:"
                  f"平均洩漏 {avg_leak:.1f} 則/場(共 {total_leak})、"
                  f"連貫性 {avg_coh:.1f}/10、角色扮演 {avg_rp:.1f}/10")
        if leak_egs:
            md.append("\n### AI 評審抓到的洩漏範例")
            for e in leak_egs:
                md.append(f"- {e}")
    md.append(f"- **平均每場**:{sp/len(ok):.1f} 句發言 / {sum(r['total_deaths'] for r in ok)/len(ok):.1f} 死亡" if ok else "")
    if errs:
        md.append(f"- ⚠️ **異常 {len(errs)} 場**:" +
                  "; ".join(f"#{r['game']} {r['error'] or '無結局'}" for r in errs[:8]))
    md.append("\n## 天數分布\n")
    dist = Counter(days)
    for d in sorted(dist):
        md.append(f"- {d} 天:{'█' * dist[d]} {dist[d]} 場")
    md.append("\n## 逐場明細\n")
    md.append("| # | 勝方 | 天數 | 死亡 | 狼刀 | 投票 | 毒 | 槍 | 發言 | 墊檔 | 壞 | 無思 | 洩漏 | 連貫 | 角色 | 預死 | 秒 |")
    md.append("|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|")
    for r in sorted(results, key=lambda x: x["game"]):
        w = {"WOLF": "🐺狼", "VILLAGE": "👥好"}.get(r["winner"], "ERR")
        c = r.get("critic") if isinstance(r.get("critic"), dict) else {}
        cl = c.get("leak_count", "-") if "error" not in c else "-"
        cc = c.get("coherence", "-") if "error" not in c else "-"
        cr = c.get("roleplay", "-") if "error" not in c else "-"
        md.append(f"| {r['game']} | {w} | {r['days']} | {r['total_deaths']} | "
                  f"{r['deaths']['wolf']} | {r['deaths']['vote']} | {r['deaths']['poison']} | "
                  f"{r['deaths']['hunter']} | {r['speeches']} | {r['fallback_speeches']} | "
                  f"{r['bad_speech']} | {r['no_thought']} | {cl} | {cc} | {cr} | "
                  f"{'是' if r['seer_died'] else '否'} | {r['secs']} |")
    out = "\n".join(md) + "\n"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(out)

    print("\n" + "=" * 50)
    print(f"[{comp_key}人] 完成 {len(ok)}/{n}  狼勝 {wolf} ({pct(wolf,len(ok))}) 好勝 {vill} ({pct(vill,len(ok))})")
    print(f"平均 {avg_days:.1f} 天  墊檔 {fb} 壞 {bad} 殘留標籤 {rt} 無思 {nt} / 共 {sp} 句")
    if crits:
        print(f"AI評審: 洩漏 {avg_leak:.1f}/場  連貫 {avg_coh:.1f}/10  角色 {avg_rp:.1f}/10")
    print(f"耗時 {elapsed/60:.1f} 分  明細已寫入 {md_path}")


if __name__ == "__main__":
    asyncio.run(main())
