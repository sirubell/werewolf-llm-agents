# Build the 16:9 presentation deck (draft). Reuses the poster's fonts/colors/figures.
# Run:  uv run --with python-pptx --with pillow python build_ppt.py
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
import os
from PIL import Image

BASE = "/Users/siru/NYCU/Special Topics/werewolf/docs/poster-assets/"
OUT  = BASE + "期末報告簡報.pptx"

EA    = os.environ.get("POSTER_EA", "微軟正黑體")   # Chinese
LATIN = "Times New Roman"                            # English

# palette (matches the poster)
BLACK  = (0x0f, 0x17, 0x2a)
SLATE  = (0x2b, 0x37, 0x4b)
HEADER = (0x37, 0x30, 0xa3)
GREEN  = (0x15, 0x80, 0x3d)
WHITE  = (0xff, 0xff, 0xff)
MUTE   = (0x47, 0x55, 0x69)
TINT   = (0xf1, 0xf4, 0xfb)
LINE   = (0xcb, 0xd5, 0xe1)

def aspect(name):
    with Image.open(BASE + name) as im:
        return im.width / im.height

prs = Presentation()
prs.slide_width  = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = 13.333, 7.5
MX = 0.62

# ---------- low-level helpers ----------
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
    tf.auto_size = MSO_AUTO_SIZE.NONE

def textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; _frame(tf); tf.vertical_anchor = anchor
    for m in ("margin_left","margin_right","margin_top","margin_bottom"):
        setattr(tf, m, Inches(0.04))
    return tb, tf

def add_para(tf, runs, first=False, align=PP_ALIGN.LEFT, space_after=8, line=1.08,
             indent=None, bullet=False, bullet_color=None, space_before=0):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align; p.space_after = Pt(space_after); p.space_before = Pt(space_before)
    try: p.line_spacing = line
    except: pass
    if indent is not None:
        pPr = p._p.get_or_add_pPr()
        pPr.set('marL', str(int(Inches(indent))))
        pPr.set('indent', str(int(-Inches(indent))))
        if bullet:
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

def rect(slide, shape, x, y, w, h, fill=None, line_rgb=None, line_w=None, adj=None):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if adj is not None: sp.adjustments[0] = adj
    if fill is None: sp.fill.background()
    else: sp.fill.solid(); sp.fill.fore_color.rgb = RGBColor(*fill)
    if line_rgb is None: sp.line.fill.background()
    else: sp.line.color.rgb = RGBColor(*line_rgb); sp.line.width = Pt(line_w or 1.0)
    sp.shadow.inherit = False
    return sp

def picture(slide, name, x, y, w):
    h = w / aspect(name)
    slide.shapes.add_picture(BASE + name, Inches(x), Inches(y), Inches(w), Inches(h))
    return h

def pic_centered(slide, name, cx, y, w):
    return picture(slide, name, cx - w/2, y, w)

def pic_fit(slide, name, x, y, maxw, maxh):
    a = aspect(name)
    w = maxw; h = w / a
    if h > maxh:
        h = maxh; w = h * a
    slide.shapes.add_picture(BASE + name, Inches(x + (maxw-w)/2), Inches(y + (maxh-h)/2), Inches(w), Inches(h))
    return w, h

def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text

PAGE = [0]
def chrome(slide, num, title):
    """Common slide chrome: number badge + title + hairline + footer page number."""
    PAGE[0] += 1
    # number badge
    bx, by, bs = MX, 0.52, 0.66
    rect(slide, MSO_SHAPE.ROUNDED_RECTANGLE, bx, by, bs, bs, fill=HEADER, adj=0.18)
    tb, tf = textbox(slide, bx, by, bs, bs, anchor=MSO_ANCHOR.MIDDLE)
    add_para(tf, [(str(num), 30, True, WHITE)], first=True, align=PP_ALIGN.CENTER, space_after=0)
    # title
    tb, tf = textbox(slide, bx + bs + 0.28, 0.5, W - (bx+bs+0.28) - MX, 0.78, anchor=MSO_ANCHOR.MIDDLE)
    add_para(tf, [(title, 30, True, BLACK)], first=True, space_after=0, line=1.0)
    # hairline
    rect(slide, MSO_SHAPE.RECTANGLE, MX, 1.4, W - 2*MX, 0.028, fill=HEADER)
    # footer
    tb, tf = textbox(slide, MX, H-0.5, W-2*MX, 0.36, anchor=MSO_ANCHOR.MIDDLE)
    p = add_para(tf, [("LLM 多代理人狼人殺", 11, False, MUTE)], first=True, space_after=0)
    tb2, tf2 = textbox(slide, W-1.6, H-0.5, 1.0, 0.36, anchor=MSO_ANCHOR.MIDDLE)
    add_para(tf2, [(str(PAGE[0]), 11, False, MUTE)], first=True, align=PP_ALIGN.RIGHT, space_after=0)
    return 1.7   # content top y

def blank_slide(tint=None):
    s = prs.slides.add_slide(BLANK)
    if tint is not None:
        rect(s, MSO_SHAPE.RECTANGLE, 0, 0, W, H, fill=tint)
    return s

# ============================================================
# SLIDE 1 — 封面
# ============================================================
s = blank_slide(tint=TINT)
# left accent band
rect(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.35, H, fill=HEADER)
# title block
tb, tf = textbox(s, 1.1, 1.55, W-2.2, 2.6, anchor=MSO_ANCHOR.TOP)
add_para(tf, [("多代理人大型語言模型", 44, True, BLACK)], first=True, align=PP_ALIGN.CENTER, space_after=2, line=1.04)
add_para(tf, [("於社交推理博弈之應用 ── 以狼人殺為例", 40, True, BLACK)], align=PP_ALIGN.CENTER, space_after=10, line=1.04)
add_para(tf, [("Multi-Agent LLMs in Social Deduction Games: A Werewolf Case Study", 19, False, MUTE, True)],
         align=PP_ALIGN.CENTER, space_after=0, line=1.0)
# hook box
hb = rect(s, MSO_SHAPE.ROUNDED_RECTANGLE, 1.9, 4.35, W-3.8, 1.18, fill=WHITE, line_rgb=HEADER, line_w=1.5, adj=0.12)
tfh = hb.text_frame; _frame(tfh); tfh.vertical_anchor = MSO_ANCHOR.MIDDLE
tfh.margin_left = Inches(0.3); tfh.margin_right = Inches(0.3)
add_para(tfh, [("讓多個大型語言模型互相欺騙、推理，玩一場狼人殺──", 19, False, SLATE)],
         first=True, align=PP_ALIGN.CENTER, space_after=2, line=1.1)
add_para(tfh, [("並把它們的", 19, False, SLATE), ("內心話", 19, True, HEADER), ("攤開給你看。", 19, False, SLATE)],
         align=PP_ALIGN.CENTER, space_after=0, line=1.1)
# authors / advisor
tb, tf = textbox(s, 1.1, 5.95, W-2.2, 1.1, anchor=MSO_ANCHOR.TOP)
add_para(tf, [("第六組　黃品程、王景誠、李柏緯", 22, True, SLATE)], first=True, align=PP_ALIGN.CENTER, space_after=4)
add_para(tf, [("指導老師：魏澤人教授", 20, False, MUTE)], align=PP_ALIGN.CENTER, space_after=0)
notes(s, "封面（0:00–0:30）。一句 hook：我們讓多個大型語言模型互相欺騙、推理，玩一場狼人殺，並把它們的內心話攤開給你看。報出組員與指導老師後直接進動機。")

# ============================================================
# SLIDE 2 — 研究動機
# ============================================================
s = blank_slide()
y = chrome(s, 1, "研究動機")
tb, tf = textbox(s, MX, y, W-2*MX, 1.3)
add_para(tf, [("狼人殺需要 ", 22, False, SLATE), ("隱藏資訊・說服・推理・欺騙", 22, True, HEADER),
              (" 四種能力，", 22, False, SLATE)], first=True, space_after=2, line=1.12)
add_para(tf, [("是檢驗 LLM「社交智能」的理想場域 ── 把遊戲當成評測沙盒，而不只是「做一個遊戲」。", 22, False, SLATE)],
         space_after=0, line=1.12)
# three questions
qy = y + 1.45
tb, tf = textbox(s, MX+0.1, qy, W-2*MX-0.2, 3.4)
qs = [
    ("LLM 能否在資訊不對稱賽局中當有策略的玩家？", "（會說謊、會帶風向）"),
    ("能否把每個 AI 的內心盤算可視化？", "（看見它如何一邊說謊、一邊知道真相）"),
    ("狼／好人兩陣營在 LLM 手上的能力差異？", "（誰天生佔優）"),
]
for i,(q,sub) in enumerate(qs):
    add_para(tf, [(f"Q{i+1}　", 22, True, HEADER), (q, 22, True, SLATE)],
             first=(i==0), space_after=1, line=1.1, indent=0.5, bullet=False, space_before=8)
    add_para(tf, [(sub, 17, False, MUTE)], space_after=0, line=1.05, indent=0.5)
notes(s, "研究動機（0:30–1:30）。狼人殺 = 隱藏資訊＋說服＋推理＋欺騙，是測 LLM 社交智能的理想場域。三個研究問題如上。比海報深的一句：這不是做遊戲，而是用遊戲當 LLM 社交智能的評測沙盒。")

# ============================================================
# SLIDE 3 — 系統架構
# ============================================================
s = blank_slide()
y = chrome(s, 2, "系統架構")
# principle banner
pb = rect(s, MSO_SHAPE.ROUNDED_RECTANGLE, MX, y, W-2*MX, 0.78, fill=HEADER, adj=0.14)
tfp = pb.text_frame; _frame(tfp); tfp.vertical_anchor = MSO_ANCHOR.MIDDLE
add_para(tfp, [("核心原則：用確定性的賽局狀態機，包住不確定的 LLM 決策。", 20, True, WHITE)],
         first=True, align=PP_ALIGN.CENTER, space_after=0)
# architecture image (left) + bullets (right)
img_y = y + 1.0
iw, ih = pic_fit(s, "architecture_hi.png", MX, img_y, 7.0, 4.5)
tb, tf = textbox(s, MX+7.3, img_y+0.1, W-(MX+7.3)-MX, 4.4)
arch = [
    ("前端", "：笨渲染器，只把事件畫出來、收人類輸入。"),
    ("後端狀態機", "：集中掌管規則與狀態，唯一真實來源。"),
    ("Agent + LLM", "：只在葉節點被呼叫，輸出發言與決策。"),
]
for i,(h0,r0) in enumerate(arch):
    add_para(tf, [(h0, 19, True, HEADER), (r0, 19, False, SLATE)],
             first=(i==0), space_after=8, line=1.12, indent=0.32, bullet=True)
add_para(tf, [("為何不用 LangGraph／AutoGen？", 18, True, SLATE)], space_after=3, line=1.1, space_before=10)
add_para(tf, [("手寫狀態機讓遊戲規則 100% 可控、可除錯；LLM 出錯也能 fallback，不被框架藏住控制流。", 17, False, MUTE)],
         space_after=0, line=1.12)
notes(s, "系統架構（1:30–3:00）。核心原則大字：確定性狀態機包住不確定的 LLM。三層：前端笨渲染器／後端狀態機（集中掌管規則與狀態）／Agent+LLM。比海報深：為什麼不用 agent 框架，手寫 FSM 讓規則 100% 可控、LLM 只在葉節點被呼叫、錯了能 fallback；框架會把控制流藏起來難除錯。")

# ============================================================
# SLIDE 4 — 方法
# ============================================================
s = blank_slide()
y = chrome(s, 3, "方法：多代理人 + 穩健輸出 + AI 守門")
tb, tf = textbox(s, MX, y, 6.9, 5.0)
meth = [
    ("多代理人・資訊不對稱", "：各 AI 有私有記憶（預言家查驗／狼隊名單）＋性格。"),
    ("狼人夜間協商", "：多狼提案 → 拍板，agent 之間互動。"),
    ("記憶 + 每日反思", "：借鏡 Stanford Generative Agents，每天壓縮成私人總結存回記憶，長局也記得自己說過的謊。"),
    ("穩健輸出", "：XML 標籤 <thought>／<speech> + 分層 fallback（解析→搶救→重試→中性墊檔），不可靠的 LLM 也不卡死。"),
    ("線上 AI 守門", "：再派一個 guard agent，在發言公開前檢查並改寫語意洩漏。"),
]
for i,(h0,r0) in enumerate(meth):
    add_para(tf, [(h0, 19, True, HEADER), (r0, 18, False, SLATE)],
             first=(i==0), space_after=9, line=1.12, indent=0.32, bullet=True)
# agent figure on the right
pic_fit(s, "agent_hi.png", MX+7.1, y+0.1, W-(MX+7.1)-MX, 4.8)
notes(s, "方法（3:00–4:30）。每個 agent：私有記憶＋性格＋角色 prompt → 資訊不對稱。狼夜協商。記憶+反思（借鏡 Generative Agents）解決 LLM 健忘／前後矛盾。穩健輸出：XML 標籤＋分層 fallback。線上 AI 守門（呼應 AI Agent 主題）：洩漏是語意問題、關鍵字補不完，交給 LLM 守；格式類瑕疵用確定性 code 根治。比海報深：靜態規則放最前面利用 context cache 省 input 成本。")

# ============================================================
# SLIDE 5 — 招牌：思維透視
# ============================================================
s = blank_slide()
y = chrome(s, 4, "招牌：思維透視")
tb, tf = textbox(s, MX, y, W-2*MX, 0.95)
add_para(tf, [("同一個 AI 的 ", 22, False, SLATE), ("公開發言 vs 內心盤算", 22, True, HEADER),
              (" 並排 → 親眼看見 LLM 說謊與真實意圖的落差（純文字 LLM 做不到）。", 22, False, SLATE)],
         first=True, space_after=0, line=1.12)
pic_fit(s, "思維透視_fig.png", MX, y+1.05, W-2*MX, 3.55)
tb, tf = textbox(s, MX, H-1.15, W-2*MX, 0.5, anchor=MSO_ANCHOR.MIDDLE)
add_para(tf, [("真實對局 Game 14 第一天：8 號狼公開跳預言家、內心知道 4 號才是真的。", 16, False, MUTE)],
         first=True, align=PP_ALIGN.CENTER, space_after=0)
notes(s, "招牌：思維透視（4:30–5:15）★本研究亮點。同一個 AI 的公開發言 vs 內心盤算並排，親眼看見 LLM 說謊與真實意圖的落差，純文字 LLM 做不到。收一句帶到 demo：接下來讓它們現場玩給你看。")

# ============================================================
# SLIDE 6 — 現場 DEMO
# ============================================================
s = blank_slide()
y = chrome(s, 5, "現場 DEMO ★ 重頭戲")
tb, tf = textbox(s, MX, y, 6.6, 4.8)
demo = [
    "開純 AI 觀戰 8（或 9）人局。",
    "中途暫停 + 開思維透視，指出某隻狼「公開跳預言家、內心知道對方才是真的」。",
    "秀投票視覺化（誰投誰）、每日反思。",
    "保險：網路／模型出狀況時切本機模型或 Mock 範例播放（?mock=1）。",
]
for i,t in enumerate(demo):
    add_para(tf, [(t, 19, False, SLATE)], first=(i==0), space_after=11, line=1.15, indent=0.32, bullet=True)
# screenshot
pic_fit(s, "Screenshot 2026-06-06 at 04-45-39 狼人殺 · 多智能體推理之夜.png", MX+6.9, y, W-(MX+6.9)-MX, 4.8)
notes(s, "現場 DEMO（5:15–8:00）★重頭戲。先在後台把局跑到第 2 天再切畫面省時。設「最多 2.5 分鐘」心理鬧鐘，超時直接切到結果。雙保險：demo 前確認模型額度、備 Mock 與本機模型。")

# ============================================================
# SLIDE 7 — 結果與發現
# ============================================================
s = blank_slide()
y = chrome(s, 6, "結果與發現")
# two charts
cw = (W - 2*MX - 0.5) / 2
pic_fit(s, "winrate_hi.png", MX, y, cw, 3.05)
pic_fit(s, "ab_guard_hi.png", MX+cw+0.5, y, cw, 3.05)
# findings
fy = y + 3.25
tb, tf = textbox(s, MX, fy, W-2*MX, 2.6)
finds = [
    [("平衡發現：", 18, True, HEADER), ("同樣 2 狼，6 人 72% → 9 人 46%，人數越多狼越被稀釋，9 人 2 狼最平衡（46:54）。", 18, False, SLATE)],
    [("核心洞察：", 18, True, HEADER), ("LLM 狼人天生佔優 ──「欺騙、帶風向」比「協作推理抓狼」容易，好人協作是弱點。", 18, False, SLATE)],
    [("AI 守門有效：", 18, True, HEADER), ("A/B 各 100 場，語意洩漏 14%→2%、狼自曝 7→0（p≈0.002）；語意交 AI、結構交 code。", 18, False, SLATE)],
]
for i,runs in enumerate(finds):
    add_para(tf, runs, first=(i==0), space_after=8, line=1.12, indent=0.34, bullet=True)
notes(s, "結果與發現（8:00–9:15）。穩定性：數百場零崩潰、發言 fallback／殘留標籤≈0%。平衡發現：2 狼時 6 人 72%→9 人 46%，9 人 2 狼最平衡。核心洞察：LLM 狼人天生佔優，欺騙帶風向比協作推理容易，好人協作弱點。AI 守門：語意洩漏 14%→2%、狼自曝 7→0、p≈0.002，格式瑕疵用 code 根治。比海報深：可量化的研究結論，不只是能跑。")

# ============================================================
# SLIDE 8 — 限制・未來・結語
# ============================================================
s = blank_slide()
y = chrome(s, 7, "限制・未來工作・結語")
tb, tf = textbox(s, MX, y, W-2*MX, 3.2)
add_para(tf, [("限制", 19, True, SLATE), ("：無跨局學習、context 衰減、單一模型；守門殘留約 2% 受便宜模型上限所限。", 19, False, SLATE)],
         first=True, space_after=10, line=1.12, indent=0.32, bullet=True)
add_para(tf, [("未來", 19, True, SLATE), ("：多模型同場較量（比較模型能力↔勝率）、強化好人協作、量化欺騙成功率、持續增強守門能力。", 19, False, SLATE)],
         space_after=10, line=1.12, indent=0.32, bullet=True)
# closing line
cb = rect(s, MSO_SHAPE.ROUNDED_RECTANGLE, MX, y+2.5, W-2*MX, 1.5, fill=HEADER, adj=0.1)
tfc = cb.text_frame; _frame(tfc); tfc.vertical_anchor = MSO_ANCHOR.MIDDLE
tfc.margin_left = Inches(0.4); tfc.margin_right = Inches(0.4)
add_para(tfc, [("LLM 已經很會「演」，", 24, True, WHITE)], first=True, align=PP_ALIGN.CENTER, space_after=2, line=1.1)
add_para(tfc, [("但要它們「合作找出真相」還很難 ── 這正是社交智能的下一個挑戰。", 24, True, WHITE)],
         align=PP_ALIGN.CENTER, space_after=0, line=1.1)
notes(s, "限制・未來・結語（9:15–10:00）。沒有 QA → 結尾就是最後印象，把發現＋未來講得有力，別用謝謝聆聽草草結束。收尾金句：LLM 已經很會演，但要它們合作找出真相還很難，這正是社交智能的下一個挑戰。")

prs.save(OUT if EA == "微軟正黑體" else OUT.replace(".pptx", "_思源.pptx"))
print("saved", OUT if EA == "微軟正黑體" else OUT.replace(".pptx", "_思源.pptx"))
