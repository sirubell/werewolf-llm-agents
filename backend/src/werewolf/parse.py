"""穩健的結構化輸出解析。本地模型輸出常不規矩,因此多層 fallback,永遠回傳合法結果。"""
from __future__ import annotations

import random
import re

# 全形/半形冒號都接受
_LABELS = ["思考", "發言", "選擇", "投票", "救人", "毒人", "理由"]


def extract_tag(text: str, tag: str) -> str | None:
    """抓 <tag>...</tag> 內容(允許跨行);沒有閉合標籤時抓開標籤到結尾。
    回傳 None 表示文字裡根本沒有這個標籤(讓上層退回其他解析)。"""
    if not text:
        return None
    m = re.search(rf"<{tag}>\s*(.*?)\s*</{tag}>", text, re.S)
    if m:
        return m.group(1).strip()
    m = re.search(rf"<{tag}>\s*(.+)", text, re.S)  # 模型忘了閉合
    if m:
        return m.group(1).strip()
    return None


def parse_tagged(text: str) -> dict[str, str]:
    """抓取「標籤: 值」格式的欄位,回傳 {label: value}。"""
    out: dict[str, str] = {}
    for label in _LABELS:
        m = re.search(rf"{label}\s*[:：]\s*(.+)", text)
        if m:
            out[label] = m.group(1).strip()
    return out


def extract_seat(field_text: str, legal_seats: list[int]) -> tuple[int, bool]:
    """從文字找出第一個對應合法座位的號碼(座位 = 號碼 - 1)。

    回傳 (seat, used_fallback)。找不到 → 隨機合法座位。
    """
    if legal_seats:
        for m in re.finditer(r"\d+", field_text or ""):
            seat = int(m.group()) - 1  # "3號" -> seat 2
            if seat in legal_seats:
                return seat, False
    return (random.choice(legal_seats) if legal_seats else -1), True


def parse_yes(field_text: str) -> bool:
    """判斷『是/否』類欄位。"""
    t = (field_text or "").strip()
    return t.startswith(("是", "對", "Y", "y", "好")) or "使用" in t and "不" not in t


def clip_speech(s: str, max_len: int = 180) -> str:
    """清掉殘留的思考/策略前綴,並把過長發言截到前幾句,避免內心話塞進公開發言。"""
    s = (s or "").strip()
    # 去殘留標籤(含被截斷的半個標籤,如 `</思考`、`<發言`、`</thinking>`)
    s = re.sub(
        r"</?\s*(思考|發言|內心|策略|分析|thought|thinking|think|speech|speak)\s*>?",
        "", s, flags=re.I).strip()
    s = re.sub(r"^\s*(思考|策略|分析|內心|內心話)\s*[:：].*?(?:\n|$)", "", s).strip()
    if len(s) <= max_len:
        return s
    parts = re.split(r"(?<=[。!?！?」])", s)
    out = ""
    for p in parts:
        if out and len(out) + len(p) > max_len:
            break
        out += p
    return (out or s[:max_len]).strip()


def speech_from(text: str, parsed: dict[str, str]) -> str:
    """取得公開發言:優先用『發言:』欄位,否則用去掉思考行後的全文。"""
    if parsed.get("發言"):
        return parsed["發言"]
    # 移除「思考:」整行(避免洩漏內心話)與殘留的「發言:」標籤
    cleaned = re.sub(r"思考\s*[:：].*", "", text).strip()
    cleaned = re.sub(r"^發言\s*[:：]\s*", "", cleaned).strip()
    return cleaned or text.strip()
