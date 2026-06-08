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
MUTE   = (0x33, 0x41, 0x55)   # secondary text — darkened for legibility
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
notes(s, "大家好，我們是第六組。這次的題目是「多代理人大型語言模型於社交推理博弈之應用，以狼人殺為例」。簡單講，我們讓好幾個大型語言模型互相欺騙、推理，一起玩一場狼人殺，而且把它們每一步的內心話都攤開給大家看。指導老師是魏澤人教授。")

# ============================================================
# SLIDE 2 — 研究動機
# ============================================================
s = blank_slide()
y = chrome(s, 1, "研究動機")
tb, tf = textbox(s, MX, y, W-2*MX, 0.9)
add_para(tf, [("狼人殺集合了 ", 20, False, SLATE), ("隱藏資訊・說服・推理・欺騙", 20, True, HEADER),
              ("，是檢驗 LLM「社交智能」的理想沙盒 ── 我們想藉它回答三件事：", 20, False, SLATE)],
         first=True, space_after=0, line=1.12)
# three pillars (現狀 → 我們的切入)
py = y + 0.95
tb, tf = textbox(s, MX, py, W-2*MX, 4.3)
pillars = [
    ("01　驗證 AI 的「自主意圖」",
     "現狀：傳統 LLM 多是「被動問答」的機率機器，少有自發的目標與策略。",
     "我們：用狼人殺的生存壓力，測 AI 能否主動形成「活下去」的策略，甚至主動說謊、帶風向。"),
    ("02　多代理人的社會化協作",
     "現狀：現有應用多停在「一對一助理」，難對應多方利益衝突的真實群體。",
     "我們：模擬陣營對抗與輿論風向，研究多個 AI 在群體中的角色扮演、結盟與對抗。"),
    ("03　把 AI 的欺騙攤開來看",
     "現狀：AI 越來越會「說一套、想一套」，真實意圖卻藏在檯面下、看不到。",
     "我們：在可控沙盒裡把「公開發言 vs 內心盤算」並排，解構它如何欺騙、何時露出破綻。"),
]
for i,(h0,now,us) in enumerate(pillars):
    add_para(tf, [(h0, 20, True, HEADER)], first=(i==0), space_after=2, line=1.1,
             space_before=(0 if i==0 else 11))
    add_para(tf, [(now, 17, False, MUTE)], space_after=1, line=1.1)
    add_para(tf, [(us, 17, False, SLATE)], space_after=0, line=1.1)
notes(s, "我們會選狼人殺，是因為它同時需要隱藏資訊、說服、推理跟欺騙，正好是檢驗 LLM 社交智能的理想沙盒。我們想用它回答三件事。第一，驗證 AI 的自主意圖：傳統的 LLM 比較像被動問答的機率機器，我們想看在狼人殺的生存壓力下，它能不能主動形成「想活下去」的策略，甚至主動說謊、帶風向。第二，多代理人的社會化協作：現在的應用大多停在一對一助理，我們讓多個 AI 在有陣營對抗、有輿論風向的環境裡，看它們怎麼扮演角色、結盟跟對抗。第三，把 AI 的欺騙攤開來看：AI 越來越會「說一套、想一套」，真實意圖通常藏在檯面下，我們在可控的沙盒裡把它的公開發言跟內心盤算並排，去解構它怎麼騙、什麼時候會露出破綻。")

# ============================================================
# SLIDE 3 — 系統架構
# ============================================================
s = blank_slide()
y = chrome(s, 2, "系統架構")
# architecture image (left) + three layers (right)
img_y = y + 0.05
iw, ih = pic_fit(s, "architecture_hi.png", MX, img_y, 7.0, 5.0)
tb, tf = textbox(s, MX+7.3, img_y+0.1, W-(MX+7.3)-MX, 5.0)
arch = [
    ("前端", "：只負責畫面呈現與接收人類輸入，不含任何遊戲邏輯。"),
    ("後端狀態機", "：集中掌管遊戲規則與狀態，調度每個 agent／玩家的發言與決策。"),
    ("Agent + LLM", "：每個 agent 扮演一名角色，輪到它時才被呼叫，輸出發言與決策。"),
]
for i,(h0,r0) in enumerate(arch):
    add_para(tf, [(h0, 19, True, HEADER), (r0, 19, False, SLATE)],
             first=(i==0), space_after=9, line=1.15, indent=0.32, bullet=True)
add_para(tf, [("為何自己手寫狀態機，而不用 agent 框架？", 18, True, SLATE)],
         space_after=3, line=1.12, space_before=12)
add_para(tf, [("狼人殺規則固定、明確（夜→日循環、勝負判定），自己寫流程最直接、最好除錯；"
              "LangGraph／AutoGen 擅長的是開放、動態的 agent 編排，用在規則固定的賽局反而是殺雞用牛刀。", 17, False, MUTE)],
         space_after=0, line=1.15)
notes(s, "整個系統分成三層。前端只負責把畫面呈現出來、接收人類輸入，不含任何遊戲邏輯。後端是一個狀態機，集中掌管所有遊戲規則跟狀態，並負責調度每個 agent 或玩家什麼時候發言、投票、做決策。每個 agent 扮演一名角色，輪到它的時候才會被呼叫，輸出發言跟決策。可能有人會問，為什麼我們自己手寫狀態機，而不用 LangGraph 或 AutoGen 這類框架？因為狼人殺的規則是固定而且明確的，就是夜晚到白天的循環加上勝負判定，自己寫流程最直接、也最好除錯；那些框架擅長的是開放、動態的 agent 編排，用在規則固定的賽局上反而是殺雞用牛刀。")

# ============================================================
# SLIDE 4 — 方法
# ============================================================
s = blank_slide()
y = chrome(s, 3, "方法：多代理人 + 結構化輸出 + AI 守門")
# compact text (narrow left column) + large agent figure (wide right)
tb, tf = textbox(s, MX, y+0.05, 3.85, 5.0)
meth = [
    ("多代理人", "：每個 agent 是獨立個體，有自己的私有記憶與性格 → 資訊不對稱。"),
    ("狼隊私密協商", "：狼在只有狼看得到的頻道各自提刀口、一人拍板；思維透視看得到這條暗線。"),
    ("記憶＋反思", "：借鏡 Generative Agents，長局也記得自己說過的謊。"),
    ("結構化輸出", "：XML 標籤 <thought>／<speech>，分開內心話與發言。"),
    ("AI 守門＋防呆", "：公開前擋掉語意洩漏；模型輸出壞掉就自動修補、重試，真的不行才用一句安全發言頂上，全場不卡死。"),
]
for i,(h0,r0) in enumerate(meth):
    add_para(tf, [(h0, 15, True, HEADER), (r0, 14, False, SLATE)],
             first=(i==0), space_after=8, line=1.15, indent=0.28, bullet=True)
# large agent figure on the right
pic_fit(s, "agent_hi.png", MX+4.0, y, W-(MX+4.0)-MX, 5.05)
notes(s, "方法上有幾個重點。第一，多代理人、資訊不對稱：每個 agent 都是獨立的個體，有自己的私有記憶，像預言家的查驗結果、狼隊的名單，還有不同的性格，所以每個 agent 掌握的資訊都不一樣。第二，狼隊的私密協商：狼會在一個只有狼看得到的頻道裡，各自提議今晚要刀誰、給理由，再由其中一隻狼拍板，這條暗線在思維透視裡也看得到。第三，記憶加上每日反思，這部分借鏡 Stanford 的 Generative Agents，每天會把當天壓縮成一段私人總結存回記憶，所以即使局數拉長，它也記得自己之前說過的謊。第四，結構化輸出，我們用 XML 標籤把內心話跟公開發言分開，程式比較好解析。最後是 AI 守門加上防呆：每句發言公開之前，會先擋掉語意洩漏；萬一模型輸出壞掉，系統會自動修補、重試，真的不行才用一句安全的中性發言頂上，讓整場不會卡住。")

# ============================================================
# SLIDE 5 — 招牌：思維透視
# ============================================================
s = blank_slide()
y = chrome(s, 4, "招牌：思維透視")
tb, tf = textbox(s, MX, y, W-2*MX, 1.2)
add_para(tf, [("同一個 AI 的 ", 22, False, SLATE), ("公開發言 vs 內心盤算", 22, True, HEADER),
              (" 並排。", 22, False, SLATE)], first=True, space_after=2, line=1.12)
add_para(tf, [("平常你只看得到檯面上的發言（也就是謊言本身）；思維透視把它藏起來的內心話一起攤開，直接對照「說的」和「想的」。", 19, False, SLATE)],
         space_after=0, line=1.15)
pic_fit(s, "思維透視_fig.png", MX, y+1.3, W-2*MX, 3.3)
tb, tf = textbox(s, MX, H-1.1, W-2*MX, 0.5, anchor=MSO_ANCHOR.MIDDLE)
add_para(tf, [("真實對局 Game 14 第一天：8 號狼公開跳預言家、內心知道 4 號才是真的。", 16, False, MUTE)],
         first=True, align=PP_ALIGN.CENTER, space_after=0)
notes(s, "這是我們最想給大家看的部分，叫做思維透視。我們把同一個 AI 的公開發言，跟它的內心盤算並排放在一起。平常你只看得到檯面上的發言，也就是它的謊言本身；但思維透視會把它藏起來的內心話一起攤開，讓你直接對照它「說的」跟「想的」。像這場真實對局，第一天的時候，8 號其實是狼，他公開跳預言家，可是內心很清楚 4 號才是真的。接下來就讓它們現場玩給大家看。")

# ============================================================
# SLIDE 6 — 現場 DEMO
# ============================================================
s = blank_slide()
PAGE[0] += 1   # 無標題列,但維持後續頁碼連續
# full-bleed demo recording — no title/text, maximize the screen
_asp = aspect("demo_poster.png")
_m = 0.12
vid_h = H - 2 * _m
vid_w = vid_h * _asp
if vid_w > W - 2 * _m:
    vid_w = W - 2 * _m
    vid_h = vid_w / _asp
vid_x = (W - vid_w) / 2
vid_y = (H - vid_h) / 2
s.shapes.add_movie(BASE + "demo.mp4", Inches(vid_x), Inches(vid_y), Inches(vid_w), Inches(vid_h),
                   poster_frame_image=BASE + "demo_poster.png", mime_type="video/mp4")
notes(s, "這是我們實際跑的一場純 AI 觀戰錄影。可以直接播這段，也可以開現場 live。重點看 2 號和 4 號這兩隻狼：他們在檯面上假跳預言家、互相掩護，夜裡私下協商要刀誰，反思裡甚至自己寫下『我們是狼人、同伴是誰、今天成功騙大家投出某人』。全程每個人的職業都顯示出來，所以可以直接對照他『說的』和『想的』。最後好人逆轉，把兩隻狼都找出來。")

# ============================================================
# SLIDE 7 — 結果與發現
# ============================================================
s = blank_slide()
y = chrome(s, 6, "結果與發現")
# two charts
cw = (W - 2*MX - 0.5) / 2
pic_fit(s, "winrate_hi.png", MX, y, cw, 2.9)
pic_fit(s, "ab_guard_hi.png", MX+cw+0.5, y, cw, 2.9)
# findings
fy = y + 3.05
tb, tf = textbox(s, MX, fy, W-2*MX, 2.6)
finds = [
    [("勝率隨人數合理變化：", 18, True, HEADER), ("同樣 2 狼，人越多、狼被稀釋，好人就越強（6 人狼勝 72% → 9 人 46%）→ 結果符合直覺，佐證賽局與 agent 設計合理。", 18, False, SLATE)],
    [("LLM 狼人佔優：", 18, True, HEADER), ("8 人局要多塞一個神職（神職 2→3）好人才追平到約 50:50 ── 對 LLM 而言「欺騙、帶風向」比「協作推理抓狼」容易，好人的協作是弱點。", 18, False, SLATE)],
    [("AI 守門有效：", 18, True, HEADER), ("語意洩漏＝把該藏的祕密當眾講出（狼自曝身分／隊友、把內心獨白照唸）；A/B 各 100 場，守門把洩漏 14%→2%、最嚴重的狼自曝 7→0。", 18, False, SLATE)],
]
for i,runs in enumerate(finds):
    add_para(tf, runs, first=(i==0), space_after=8, line=1.12, indent=0.34, bullet=True)
notes(s, "先看左邊這張圖。它想說的是，在固定 2 隻狼的情況下，人數越多、狼被稀釋，好人就越強，從 6 人的時候狼勝 72%，到 9 人降到 46%。這個趨勢很符合直覺，也佐證我們的賽局跟 agent 設計是合理的、不是亂數。不過更重要的發現是，LLM 的狼人其實天生佔優：以 8 人局來說，我們得多放一個神職、從 2 個加到 3 個，好人才追平到大約五五波。這代表對 LLM 來說，欺騙、帶風向比協作推理抓狼容易，好人的協作是弱點。右邊是 AI 守門的效果。所謂語意洩漏，就是把該藏的祕密當眾講出來，像狼自己曝身分、講出隊友，或是把內心獨白照唸出來。我們做了 A/B 對照、各 100 場，守門把洩漏從 14% 壓到 2%，最嚴重的狼自曝更是從 7 次降到 0。")

# ============================================================
# SLIDE 8 — 限制・未來・結語
# ============================================================
s = blank_slide()
y = chrome(s, 7, "限制・未來工作・結語")
colw = (W - 2*MX - 0.5) / 2
# 限制 (left column)
tb, tf = textbox(s, MX, y, colw, 3.1)
add_para(tf, [("限制", 20, True, HEADER)], first=True, space_after=7)
lim = [
    "單一模型、無跨局學習：全程同一個 LLM，每局記憶各自獨立，沒比較模型差異、agent 也不會跨局成長。",
    "長局 context 會衰減：早期發言被擠出視窗，agent 可能漏掉前面的線索。",
    "說謊品質難量化：只能靠勝率／洩漏率間接觀察，缺乏「騙得好不好」的客觀指標。",
    "守門殘留約 2%：極少數內心獨白旁白仍漏接，受便宜模型上限所限。",
]
for t in lim:
    add_para(tf, [(t, 16, False, SLATE)], space_after=7, line=1.12, indent=0.3, bullet=True)
# 未來 (right column)
tb, tf = textbox(s, MX+colw+0.5, y, colw, 3.1)
add_para(tf, [("未來工作", 20, True, HEADER)], first=True, space_after=7)
fut = [
    "多模型同場較量：不同模型分飾不同玩家，量出「模型能力強不強」和「勝率／欺騙力」的關聯。",
    "補強好人協作：好人是弱勢方，設計機制讓他們更會交叉驗證、共享情報。",
    "量化欺騙能力：設計指標（成功誤導的票數、身分存活時間）客觀衡量說謊成效。",
    "持續增強守門：用更強模型或多層守門，把殘留洩漏推向 0。",
]
for t in fut:
    add_para(tf, [(t, 16, False, SLATE)], space_after=7, line=1.12, indent=0.3, bullet=True)
# closing line
cb = rect(s, MSO_SHAPE.ROUNDED_RECTANGLE, MX, 5.05, W-2*MX, 1.45, fill=HEADER, adj=0.1)
tfc = cb.text_frame; _frame(tfc); tfc.vertical_anchor = MSO_ANCHOR.MIDDLE
tfc.margin_left = Inches(0.4); tfc.margin_right = Inches(0.4)
add_para(tfc, [("LLM 已經很會「演」，", 24, True, WHITE)], first=True, align=PP_ALIGN.CENTER, space_after=2, line=1.1)
add_para(tfc, [("但要它們「合作找出真相」還很難 ── 這正是社交智能的下一個挑戰。", 24, True, WHITE)],
         align=PP_ALIGN.CENTER, space_after=0, line=1.1)
notes(s, "最後談限制跟未來。限制上，我們全程用同一個模型、也沒有跨局學習，每局記憶各自獨立；局數一長 context 會衰減，早期的發言會被擠出視窗；說謊的品質也很難客觀量化，目前只能用勝率跟洩漏率間接觀察；守門也還有大概 2% 漏接，受限於我們用的便宜模型。未來方面，我們想讓不同模型同場較量，看模型能力強弱跟勝率、欺騙力的關聯；也想補強好人的協作、設計指標來量化欺騙成效，並持續增強守門，把殘留的洩漏推向 0。總結一句話：LLM 已經很會「演」了，但要它們「合作找出真相」還很難，而這正是社交智能的下一個挑戰。謝謝大家。")

prs.save(OUT if EA == "微軟正黑體" else OUT.replace(".pptx", "_思源.pptx"))
print("saved", OUT if EA == "微軟正黑體" else OUT.replace(".pptx", "_思源.pptx"))
