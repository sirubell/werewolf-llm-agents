# Build the conference poster on top of the TA template (preserves master background + title placeholders).
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
import os
from PIL import Image

BASE = "/Users/siru/NYCU/Special Topics/werewolf/docs/poster-assets/"
TEMPLATE = BASE + "POSTER_研討會_Template.pptx"
OUT = BASE + "模組期末報告海報.pptx"

EA = os.environ.get("POSTER_EA", "微軟正黑體")   # Chinese (override for backup font versions)
LATIN = "Times New Roman"   # English

# palette
BLACK  = (0x00, 0x00, 0x00)
INK    = (0x1e, 0x29, 0x3b)
SLATE  = (0x2b, 0x37, 0x4b)
HEADER = (0x37, 0x30, 0xa3)   # uniform card-header color
BORDERC= (0xcb, 0xd5, 0xe1)   # neutral card border
WHITE  = (0xff, 0xff, 0xff)
MUTE   = (0x47, 0x55, 0x69)
GREEN  = (0x15, 0x80, 0x3d)
TINT   = (0xf1, 0xf4, 0xfb)

def aspect(name):  # w/h, read from the actual rendered PNG
    with Image.open(BASE + name) as im:
        return im.width / im.height

BODY = 32      # body font (all body text)
HEAD = 36      # card header font
CAP  = 22      # figure caption font

prs = Presentation(TEMPLATE)
slide = prs.slides[0]

# ---------- helpers ----------
def set_run(run, size, bold, rgb, italic=False):
    f = run.font
    f.size = Pt(size); f.bold = bold; f.italic = italic
    f.color.rgb = RGBColor(*rgb); f.name = LATIN
    rPr = run._r.get_or_add_rPr()
    for tag, face in (("a:ea", EA), ("a:cs", LATIN)):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {}); rPr.append(el)
        el.set("typeface", face)

def _frame(tf):
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE   # fixed height -> user can resize box in PowerPoint

def textbox(x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; _frame(tf); tf.vertical_anchor = anchor
    for m in ("margin_left","margin_right","margin_top","margin_bottom"):
        setattr(tf, m, Inches(0.04))
    return tb, tf

def add_para(tf, runs, first=False, align=PP_ALIGN.LEFT, space_after=6, line=1.05, indent=None,
             bullet=False, bullet_color=None):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align; p.space_after = Pt(space_after); p.space_before = Pt(0)
    try: p.line_spacing = line
    except: pass
    if indent is not None:
        pPr = p._p.get_or_add_pPr()
        pPr.set('marL', str(int(Inches(indent))))
        pPr.set('indent', str(int(-Inches(indent))))
        if bullet:
            # real hanging bullet -> text always starts at marL (aligns latin & CJK lines)
            bc = bullet_color or HEADER
            buClr = pPr.makeelement(qn('a:buClr'), {})
            srgb = pPr.makeelement(qn('a:srgbClr'), {}); srgb.set('val', '%02X%02X%02X' % bc)
            buClr.append(srgb)
            buFont = pPr.makeelement(qn('a:buFont'), {}); buFont.set('typeface', 'Arial')
            buChar = pPr.makeelement(qn('a:buChar'), {}); buChar.set('char', '•')
            for el in (buClr, buFont, buChar): pPr.append(el)
    for r in runs:
        t, s, b, c = r[0], r[1], r[2], r[3]
        it = r[4] if len(r) > 4 else False
        run = p.add_run(); run.text = t
        set_run(run, s, b, c, italic=it)
    return p

HH = 1.05   # card header height
def card(x, y, w, h, title):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.adjustments[0] = 0.025
    box.fill.solid(); box.fill.fore_color.rgb = RGBColor(*WHITE)
    box.line.color.rgb = RGBColor(*BORDERC); box.line.width = Pt(1.5)
    box.shadow.inherit = False
    hd = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(HH))
    hd.adjustments[0] = 0.08
    hd.fill.solid(); hd.fill.fore_color.rgb = RGBColor(*HEADER)
    hd.line.fill.background(); hd.shadow.inherit = False
    tf = hd.text_frame; _frame(tf); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.32); tf.margin_right = Inches(0.2)
    add_para(tf, [(title, HEAD, True, WHITE)], first=True, align=PP_ALIGN.LEFT, space_after=0)
    return y + HH + 0.20

def add_image_centered(path, cx, w, y):
    h = w / aspect(os.path.basename(path))
    slide.shapes.add_picture(path, Inches(cx - w/2), Inches(y), Inches(w), Inches(h))
    return h

def caption(cx, y, w, text, color=MUTE, size=CAP, bold=False):
    tb, tf = textbox(cx - w/2, y, w, 0.7)
    add_para(tf, [(text, size, bold, color)], first=True, align=PP_ALIGN.CENTER, space_after=0)

def placeholder(x, y, w, h, label):
    ph = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    ph.adjustments[0] = 0.02
    ph.fill.solid(); ph.fill.fore_color.rgb = RGBColor(*TINT)
    ph.line.color.rgb = RGBColor(*HEADER); ph.line.width = Pt(1.5)
    ph.shadow.inherit = False
    ln = ph.line._get_or_add_ln()
    d = ln.makeelement(qn('a:prstDash'), {}); d.set('val','dash'); ln.append(d)
    tf = ph.text_frame; _frame(tf); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    add_para(tf, [(label, 26, True, HEADER)], first=True, align=PP_ALIGN.CENTER, space_after=0)

# ---------- title / author / advisor ----------
shp = {s.shape_id: s for s in slide.shapes}
t = shp[4].text_frame; t.clear(); _frame(t)
add_para(t, [("多代理人大型語言模型於社交推理博弈之應用 ── 以狼人殺為例", 64, True, BLACK)],
         first=True, align=PP_ALIGN.CENTER, space_after=10, line=1.0)
add_para(t, [("Multi-Agent LLMs in Social Deduction Games: A Werewolf Case Study", 64, False, BLACK)],
         align=PP_ALIGN.CENTER, space_after=0, line=1.0)
shp[4].left = Inches(1.05); shp[4].top = Inches(2.85); shp[4].width = Inches(31.0); shp[4].height = Inches(3.6)

a = shp[6].text_frame; a.clear(); _frame(a)
add_para(a, [("第六組　黃品程、王景誠、李柏緯", 44, True, BLACK)], first=True, align=PP_ALIGN.CENTER, space_after=0)
shp[6].left = Inches(4.0); shp[6].top = Inches(6.65); shp[6].width = Inches(25.1); shp[6].height = Inches(1.0)

av = shp[7].text_frame; av.clear(); _frame(av)
add_para(av, [("指導老師：魏澤人教授", 44, True, BLACK)], first=True, align=PP_ALIGN.CENTER, space_after=0)
shp[7].left = Inches(4.0); shp[7].top = Inches(7.8); shp[7].width = Inches(25.1); shp[7].height = Inches(1.0)

shp[5]._element.getparent().remove(shp[5]._element)  # delete instruction box

# ---------- geometry ----------
LX, LW = 1.3, 14.9
RX, RW = 16.7, 14.9
PAD = 0.34
LCX = LX + LW/2
RCX = RX + RW/2

# ===== LEFT COLUMN =====
# C1 研究動機
y = card(LX, 9.2, LW, 5.6, "1  研究動機")
tb, tf = textbox(LX+PAD, y, LW-2*PAD, 4.0)
add_para(tf, [("狼人殺需要", BODY, False, SLATE), ("隱藏資訊・說服・推理・欺騙", BODY, True, HEADER),
              ("四種能力，是檢驗 LLM「社交智能」的理想場域。", BODY, False, SLATE)],
         first=True, space_after=8, line=1.05)
for txt in ["LLM 能否在資訊不對稱賽局中當有策略的玩家（說謊・帶風向）？",
            "能否將每個 AI 的內心盤算可視化，看見它如何欺騙？",
            "狼／好人兩陣營在 LLM 手上的能力差異？"]:
    add_para(tf, [(txt, BODY, False, SLATE)], space_after=6, line=1.05, indent=0.34, bullet=True)

# C2 系統架構 (stacked: architecture big on top, FSM big below)
y = card(LX, 14.9, LW, 25.8, "2  系統架構")
h1 = add_image_centered(BASE+"architecture_hi.png", LCX, 13.4, y)
caption(LCX, y+h1+0.05, 14.4, "三層：前端純渲染／後端狀態機集中掌管狀態／Agent + LLM", color=SLATE)
y2 = y + h1 + 0.72
h2 = add_image_centered(BASE+"fsm_hi.png", LCX, 12.6, y2)
caption(LCX, y2+h2+0.05, 14.4, "遊戲引擎狀態機：夜→日階段循環 + 勝負判定", color=SLATE)

# ===== RIGHT COLUMN =====
# C4 方法重點 (trimmed) + agent diagram
y = card(RX, 9.2, RW, 11.0, "3  方法重點")
tb, tf = textbox(RX+PAD, y, RW-2*PAD, 3.2)
meth = [
    ("多代理人・資訊不對稱", "：各 AI 有私有記憶＋性格。"),
    ("狼人夜間協商、每日反思", "自己的判斷。"),
    ("線上 AI 守門", "：發言公開前擋掉語意洩漏。"),
]
for i,(head,rest) in enumerate(meth):
    add_para(tf, [(head, BODY, True, HEADER), (rest, BODY, False, SLATE)],
             first=(i==0), space_after=7, line=1.05, indent=0.34, bullet=True)
ay = y + 1.9
ha = add_image_centered(BASE+"agent_hi.png", RCX, 10.8, ay)
caption(RCX, ay+ha+0.04, 14.4, "Agent 層：context 靜／動態組裝 → XML 輸出 → 分層 fallback", color=SLATE)

# C5 核心特色：思維透視 (screenshot placeholder)
C5T, C5H = 20.6, 7.0
y = card(RX, C5T, RW, C5H, "4  核心特色：思維透視")
tb, tf = textbox(RX+PAD, y, RW-2*PAD, 2.6)
add_para(tf, [("同一 agent 的", BODY, False, SLATE), ("公開發言 vs 內心盤算", BODY, True, HEADER),
              ("並列，", BODY, False, SLATE)],
         first=True, space_after=4, line=1.05)
add_para(tf, [("→ 直接看見 LLM 一邊說謊、一邊知道真相。", BODY, False, SLATE)],
         space_after=0, line=1.05)
# 思維透視:真實 Game 14 第 1 天三句並列(淺色卡圖,8號狼 / 4號真預言家 / 5號狼)
ph_y = y + 1.4
_tw = RW - 0.5
_th = _tw / aspect("思維透視_fig.png")
_ty = ph_y
slide.shapes.add_picture(BASE+"思維透視_fig.png", Inches(RCX - _tw/2), Inches(_ty), Inches(_tw), Inches(_th))

# C6 實驗與結果
y = card(RX, 28.0, RW, 8.2, "5  實驗與結果")
tb, tf = textbox(RX+PAD, y, RW-2*PAD, 0.65)
add_para(tf, [("DeepSeek V4 Flash・全 AI 觀戰・每組 100 場", 24, False, MUTE)],
         first=True, align=PP_ALIGN.CENTER, space_after=0)
cy = y + 0.7
ciw = 6.5; cgap = 0.4
lx = RCX - (ciw + cgap/2)
rx = RCX + cgap/2
hw = add_image_centered(BASE+"winrate_hi.png", lx+ciw/2, ciw, cy)
hg = add_image_centered(BASE+"ab_guard_hi.png", rx+ciw/2, ciw, cy)
capy = cy + max(hw, hg) + 0.05
caption(lx+ciw/2, capy, ciw+0.4, "實驗一：9人2狼最平衡（46:54）", color=SLATE, size=24)
caption(rx+ciw/2, capy, ciw+0.4, "實驗二：守門把語意洩漏 14%→2%", color=SLATE, size=24)

# C7 發現・討論與未來
y = card(RX, 36.7, RW, 4.6, "6  發現・討論與未來")
tb, tf = textbox(RX+PAD, y, RW-2*PAD, 3.2)
for i,txt in enumerate([
    "狼陣營天生佔優：欺騙、帶風向比推理抓狼容易。",
    "「用 AI 檢查 AI」有效：語意洩漏交 LLM 守門。",
    "限制：說謊品質難客觀量化，目前僅能間接觀察。",
    "未來：多模型同場較量、持續增強守門能力。",
]):
    add_para(tf, [(txt, BODY, False, SLATE)], first=(i==0), space_after=7, line=1.05, indent=0.34, bullet=True)

# ===== FOOTER (tech-stack strip: each logo paired with its name) =====
# Style switch (compare layouts):  current | flush | noborder | notitle
STYLE = os.environ.get("FOOTER_STYLE", "noborder")   # chosen: no outer card frame
FB_L, FB_W = 1.3, 30.3
FB_T, FB_H = 42.2, 3.45
logos = [("python","Python"), ("fastapi","FastAPI"), ("react","React"),
         ("vite","Vite"), ("deepseek","DeepSeek"), ("ollama","Ollama")]
lsz = 1.65
nm_h = 0.74
ly = FB_T + (FB_H - (lsz + nm_h))/2              # vertically center the logo+name unit

# --- outer card (skip for noborder) ---
if STYLE != "noborder":
    fb = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(FB_L), Inches(FB_T), Inches(FB_W), Inches(FB_H))
    fb.adjustments[0] = 0.08
    fb.fill.solid(); fb.fill.fore_color.rgb = RGBColor(*WHITE)
    fb.line.color.rgb = RGBColor(*HEADER); fb.line.width = Pt(2.0)
    fb.shadow.inherit = False

# --- "技術棧" block (skip for notitle) ---
if STYLE == "flush":
    # full-height dark block, flush to the footer's top/bottom/left edges
    blk_x, blk_y, blk_w, blk_h = FB_L, FB_T, 5.2, FB_H
    blk_adj = 0.08
elif STYLE == "notitle":
    blk_x = None
else:  # current / noborder -> inset rounded tab on the left
    blk_x, blk_y, blk_w, blk_h = FB_L + 0.16, FB_T + 0.16, 5.1, FB_H - 0.32
    blk_adj = 0.10

if STYLE != "notitle":
    blk = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(blk_x), Inches(blk_y), Inches(blk_w), Inches(blk_h))
    blk.adjustments[0] = blk_adj
    blk.fill.solid(); blk.fill.fore_color.rgb = RGBColor(*HEADER)
    blk.line.fill.background(); blk.shadow.inherit = False
    tfl = blk.text_frame; _frame(tfl); tfl.vertical_anchor = MSO_ANCHOR.MIDDLE
    add_para(tfl, [("技術棧", 52, True, WHITE)], first=True, align=PP_ALIGN.CENTER, space_after=0)
    area_x = blk_x + blk_w + 0.55                # logo strip starts right of the block
    area_w = (FB_L + FB_W) - area_x - 0.3
else:
    # no title -> logos centered across the whole footer
    area_x = FB_L + 0.6
    area_w = FB_W - 1.2

cell = area_w / len(logos)
for i,(key,nm) in enumerate(logos):
    cx = area_x + cell*(i+0.5)
    slide.shapes.add_picture(BASE+f"logos/{key}_c.png", Inches(cx-lsz/2), Inches(ly), Inches(lsz), Inches(lsz))
    tbn, tfn = textbox(cx-cell/2, ly+lsz+0.06, cell, nm_h, anchor=MSO_ANCHOR.TOP)
    add_para(tfn, [(nm, 34, True, SLATE)], first=True, align=PP_ALIGN.CENTER, space_after=0)

OUT2 = OUT if STYLE == "noborder" else OUT.replace(".pptx", f"_{STYLE}.pptx")
if EA != "微軟正黑體":                       # backup font version -> separate file
    OUT2 = OUT2.replace(".pptx", "_思源.pptx")
prs.save(OUT2)
print("saved", OUT2)
